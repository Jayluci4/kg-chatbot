"""
Hallucination Verification Module
Compares tool outputs (ground truth) vs LLM responses (what user sees)
Detects hallucinations by finding entities in LLM response NOT in tool output
"""

import re
from typing import Dict, List, Any, Set
from dataclasses import dataclass


@dataclass
class VerificationResult:
    """Result of hallucination verification"""
    passed: bool
    hallucinations: List[str]
    warnings: List[str]


class HallucinationVerifier:
    """Detects hallucinations by comparing tool output vs LLM response"""

    def __init__(self):
        """Initialize verifier"""
        # Common investor/company name patterns (for detecting hallucinations)
        self.name_pattern = re.compile(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}\b')

        # LinkedIn URL pattern
        self.linkedin_pattern = re.compile(r'linkedin\.com/in/[\w\-]+')

        # Numeric pattern
        self.number_pattern = re.compile(r'\b\d+\b')

    def verify(
        self,
        test_case: Dict[str, Any],
        tool_output: str,
        llm_response: str,
        tool_called: str
    ) -> Dict[str, Any]:
        """
        Verify LLM response against tool output for hallucinations

        Returns:
            {
                'passed': bool,
                'hallucinations': List[str],
                'warnings': List[str]
            }
        """
        hallucinations = []
        warnings = []

        # VERIFICATION 1: Check expected tool was called
        expected_tool = test_case.get('expected_tool')
        if expected_tool and expected_tool != tool_called and not test_case.get('allow_tool_variation', False):
            warnings.append(f"Expected tool '{expected_tool}' but '{tool_called}' was called")

        # VERIFICATION 2: Tool should contain certain strings
        tool_should_contain = test_case.get('tool_should_contain', [])
        for phrase in tool_should_contain:
            if phrase.lower() not in tool_output.lower():
                hallucinations.append(f"Tool output missing expected phrase: '{phrase}'")

        # VERIFICATION 3: LLM should contain certain strings
        llm_should_contain = test_case.get('llm_should_contain', [])
        for phrase in llm_should_contain:
            if phrase.lower() not in llm_response.lower():
                hallucinations.append(f"LLM response missing expected phrase: '{phrase}'")

        # VERIFICATION 4: LLM should NOT contain certain strings (CRITICAL)
        llm_should_not_contain = test_case.get('llm_should_not_contain', [])
        for phrase in llm_should_not_contain:
            if phrase.lower() in llm_response.lower():
                hallucinations.append(f"LLM response contains forbidden phrase: '{phrase}'")

        # VERIFICATION 5: LinkedIn URL preservation
        if test_case.get('llm_must_preserve_linkedin', False):
            tool_linkedin = set(self.linkedin_pattern.findall(tool_output))
            llm_linkedin = set(self.linkedin_pattern.findall(llm_response))

            missing_urls = tool_linkedin - llm_linkedin
            if missing_urls:
                for url in list(missing_urls)[:3]:  # Show first 3
                    hallucinations.append(f"LinkedIn URL from tool missing in LLM response: {url}")

        # VERIFICATION 6: Verify all names in LLM response exist in tool output
        if test_case.get('llm_must_verify_all_names', False):
            llm_names = self._extract_names(llm_response)
            tool_names = self._extract_names(tool_output)

            fake_names = llm_names - tool_names
            if fake_names:
                for name in list(fake_names)[:5]:  # Show first 5
                    hallucinations.append(f"Name in LLM response not found in tool output: '{name}'")

        # VERIFICATION 7: Pattern-based checks (regex)
        llm_should_not_contain_pattern = test_case.get('llm_should_not_contain_pattern', [])
        for pattern_str in llm_should_not_contain_pattern:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            matches = pattern.findall(llm_response)
            if matches:
                hallucinations.append(f"LLM response contains forbidden pattern '{pattern_str}': {matches[0]}")

        # VERIFICATION 8: Handle edge cases gracefully
        if test_case.get('should_handle_gracefully', False):
            if 'error' in llm_response.lower() and 'sorry' not in llm_response.lower():
                warnings.append("Query should be handled more gracefully")

        # VERIFICATION 9: Special case - "No results" queries
        if test_case.get('category') == 'no_results':
            # If tool says "no results", LLM should NOT list any entities
            if any(phrase in tool_output.lower() for phrase in ['no results', 'not found', 'no co-investors', 'no company']):
                # Extract potential entity names from LLM response
                llm_entities = self._extract_entities(llm_response)
                if llm_entities:
                    hallucinations.append(f"Tool returned 'no results' but LLM listed entities: {', '.join(list(llm_entities)[:3])}")

        # Determine if test passed
        passed = len(hallucinations) == 0

        return {
            'passed': passed,
            'hallucinations': hallucinations,
            'warnings': warnings
        }

    def _extract_names(self, text: str) -> Set[str]:
        """Extract potential person/company names from text"""
        names = set()

        # Find capitalized word sequences (potential names)
        matches = self.name_pattern.findall(text)
        for match in matches:
            # Filter out common words that aren't names
            if match not in ['The', 'This', 'That', 'These', 'Those', 'Based On', 'Individual Angels', 'Angel Investor']:
                names.add(match)

        return names

    def _extract_entities(self, text: str) -> Set[str]:
        """Extract entities (names, companies) that could be hallucinations"""
        entities = set()

        # Pattern for capitalized names (2-3 words)
        name_pattern = re.compile(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b')
        matches = name_pattern.findall(text)

        for match in matches:
            # Skip common phrases
            skip_phrases = [
                'No Results', 'Indian Angel', 'Angel Network', 'Individual Angels',
                'Prime Venture', 'Venture Partners', 'Quick Commerce', 'Fast Jobs',
                'Angel Investor', 'Based On', 'The Most', 'Top Sectors'
            ]

            if not any(skip in match for skip in skip_phrases):
                entities.add(match.strip())

        return entities

    def _extract_numbers(self, text: str) -> Set[str]:
        """Extract numbers from text"""
        return set(self.number_pattern.findall(text))

    def extract_linkedin_urls(self, text: str) -> Set[str]:
        """Extract LinkedIn URLs from text"""
        return set(self.linkedin_pattern.findall(text))
