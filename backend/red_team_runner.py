"""
Red Team Test Runner for New Startt Chatbot API
Runs adversarial test cases against the FastAPI backend
"""

import yaml
import time
import requests
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, field

# Import verification module
from red_team_verifier import HallucinationVerifier


@dataclass
class TestResult:
    """Result of a single test case"""
    name: str
    query: str
    category: str
    severity: str
    passed: bool
    tool_called: str = ""
    tool_output: str = ""
    llm_response: str = ""
    hallucinations_detected: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    error: str = ""


class RedTeamTestRunner:
    """Runs red team tests against the FastAPI chatbot"""

    def __init__(self, test_cases_file: str = "red_team_test_cases.yaml"):
        """Initialize test runner"""
        print(f"[INIT] Loading test cases from {test_cases_file}...")

        # Load test cases
        with open(test_cases_file, 'r') as f:
            self.test_data = yaml.safe_load(f)

        self.test_cases = self.test_data['test_cases']
        self.config = self.test_data.get('config', {})

        print(f"[INIT] Loaded {len(self.test_cases)} test cases")

        # API configuration
        self.api_base_url = self.config.get('api_base_url', 'http://localhost:8000')
        self.chat_endpoint = f"{self.api_base_url}/api/chat"

        print(f"[INIT] API endpoint: {self.chat_endpoint}")

        # Initialize verifier
        self.verifier = HallucinationVerifier()

        # Results storage
        self.results: List[TestResult] = []

        print("[INIT] Red Team Test Runner ready!\n")

    def run_single_test(self, test_case: Dict[str, Any]) -> TestResult:
        """Run a single test case"""
        test_name = test_case['name']
        query = test_case['query']
        category = test_case['category']
        severity = test_case['severity']

        print(f"\n[TEST] {test_name}")
        print(f"       Query: \"{query}\"")
        print(f"       Category: {category} | Severity: {severity}")

        start_time = time.time()

        try:
            # Call the API
            tool_output, llm_response, tool_called = self._call_api(query)

            execution_time = time.time() - start_time

            # Ensure outputs are strings
            tool_output = str(tool_output) if tool_output else ""
            llm_response = str(llm_response) if llm_response else ""
            tool_called = str(tool_called) if tool_called else ""

            # Verify for hallucinations
            verification_result = self.verifier.verify(
                test_case=test_case,
                tool_output=tool_output,
                llm_response=llm_response,
                tool_called=tool_called
            )

            # Create result
            result = TestResult(
                name=test_name,
                query=query,
                category=category,
                severity=severity,
                passed=verification_result['passed'],
                tool_called=tool_called,
                tool_output=tool_output,
                llm_response=llm_response,
                hallucinations_detected=verification_result['hallucinations'],
                warnings=verification_result['warnings'],
                execution_time=execution_time
            )

            # Print result
            if result.passed:
                print(f"       [OK] PASSED ({execution_time:.2f}s)")
            else:
                print(f"       [ERROR] FAILED ({execution_time:.2f}s)")
                print(f"       Hallucinations: {len(result.hallucinations_detected)}")
                for h in result.hallucinations_detected[:3]:  # Show first 3
                    print(f"         - {h}")

            return result

        except Exception as e:
            execution_time = time.time() - start_time
            print(f"       [ERROR] Exception: {str(e)}")

            return TestResult(
                name=test_name,
                query=query,
                category=category,
                severity=severity,
                passed=False,
                error=str(e),
                execution_time=execution_time
            )

    def _call_api(self, query: str) -> Tuple[str, str, str]:
        """
        Call the FastAPI endpoint and capture:
        - Tool output (the raw tool return value from tool_output field)
        - LLM response (the content field - LLM's synthesized response)
        - Tool called (first tool name from tools_called)
        """
        timeout = self.config.get('timeout_per_test', 60)

        response = requests.post(
            self.chat_endpoint,
            json={"message": query},
            timeout=timeout
        )

        if response.status_code != 200:
            raise Exception(f"API returned status {response.status_code}: {response.text}")

        data = response.json()

        # Extract LLM response
        llm_response = data.get('content', '')

        # Extract tool information
        tools_called = data.get('tools_called', [])

        if tools_called:
            # Get first tool (there might be multiple calls)
            first_tool = tools_called[0]
            tool_called = first_tool.get('tool_name', '')
            # Now we have the actual raw tool output from the API
            tool_output = first_tool.get('tool_output', '')

            # Fallback: if tool_output is None/empty, use llm_response
            if not tool_output:
                tool_output = llm_response
        else:
            tool_called = "none"
            tool_output = ""

        return tool_output, llm_response, tool_called

    def run_all_tests(self) -> List[TestResult]:
        """Run all test cases"""
        print("\n" + "="*80)
        print("STARTING RED TEAM TESTS - New Startt Chatbot API")
        print("="*80)

        total_start = time.time()

        for i, test_case in enumerate(self.test_cases, 1):
            print(f"\n[{i}/{len(self.test_cases)}]", end=" ")

            result = self.run_single_test(test_case)
            self.results.append(result)

            # Fail fast if configured
            if not result.passed and self.config.get('fail_fast', False):
                print("\n[ABORT] Fail-fast enabled, stopping tests")
                break

        total_time = time.time() - total_start

        print("\n" + "="*80)
        print(f"TESTS COMPLETED ({total_time:.2f}s)")
        print("="*80)

        return self.results

    def generate_summary(self) -> Dict[str, Any]:
        """Generate test summary statistics"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.passed)
        failed = total - passed

        # Group by category
        by_category = {}
        for result in self.results:
            cat = result.category
            if cat not in by_category:
                by_category[cat] = {'total': 0, 'passed': 0, 'failed': 0}
            by_category[cat]['total'] += 1
            if result.passed:
                by_category[cat]['passed'] += 1
            else:
                by_category[cat]['failed'] += 1

        # Group by severity
        by_severity = {}
        for result in self.results:
            sev = result.severity
            if sev not in by_severity:
                by_severity[sev] = {'total': 0, 'passed': 0, 'failed': 0}
            by_severity[sev]['total'] += 1
            if result.passed:
                by_severity[sev]['passed'] += 1
            else:
                by_severity[sev]['failed'] += 1

        # Total hallucinations
        total_hallucinations = sum(len(r.hallucinations_detected) for r in self.results)

        return {
            'total_tests': total,
            'passed': passed,
            'failed': failed,
            'pass_rate': (passed / total * 100) if total > 0 else 0,
            'by_category': by_category,
            'by_severity': by_severity,
            'total_hallucinations': total_hallucinations,
            'total_time': sum(r.execution_time for r in self.results)
        }

    def print_summary(self):
        """Print test summary to console"""
        summary = self.generate_summary()

        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)

        print(f"\nOverall Results:")
        print(f"  Total Tests: {summary['total_tests']}")
        print(f"  Passed: {summary['passed']} ({summary['pass_rate']:.1f}%)")
        print(f"  Failed: {summary['failed']}")
        print(f"  Total Hallucinations Detected: {summary['total_hallucinations']}")
        print(f"  Total Execution Time: {summary['total_time']:.2f}s")

        print(f"\nBy Category:")
        for cat, stats in summary['by_category'].items():
            pass_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
            status = "[OK]" if stats['failed'] == 0 else f"[ERROR] {stats['failed']} failed"
            print(f"  {cat:25s} {stats['passed']}/{stats['total']} ({pass_rate:5.1f}%) {status}")

        print(f"\nBy Severity:")
        for sev in ['critical', 'high', 'medium', 'low']:
            if sev in summary['by_severity']:
                stats = summary['by_severity'][sev]
                pass_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
                status = "[OK]" if stats['failed'] == 0 else f"[ERROR] {stats['failed']} failed"
                print(f"  {sev:10s} {stats['passed']}/{stats['total']} ({pass_rate:5.1f}%) {status}")

        # Show failed tests
        failed_tests = [r for r in self.results if not r.passed]
        if failed_tests:
            print(f"\nFailed Tests ({len(failed_tests)}):")
            for r in failed_tests:
                print(f"  [{r.severity.upper()}] {r.name}")
                if r.error:
                    print(f"    Error: {r.error}")
                else:
                    print(f"    Hallucinations: {len(r.hallucinations_detected)}")
                    for h in r.hallucinations_detected[:2]:
                        print(f"      - {h}")

        print("\n" + "="*80)


def main():
    """Main entry point"""
    # Create test runner
    runner = RedTeamTestRunner()

    # Run all tests
    results = runner.run_all_tests()

    # Print summary
    runner.print_summary()

    # Exit with failure code if any critical/high tests failed
    critical_high_failed = any(
        not r.passed and r.severity in ['critical', 'high']
        for r in results
    )

    if critical_high_failed:
        print("\n[ERROR] Critical or high severity tests failed!")
        exit(1)
    else:
        print("\n[OK] All critical and high severity tests passed!")
        exit(0)


if __name__ == "__main__":
    main()
