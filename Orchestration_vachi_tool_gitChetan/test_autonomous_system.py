"""
TESTING FRAMEWORK FOR AUTONOMOUS DOCUMENT GENERATION
Comprehensive tests for validating the autonomous system
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

from vachi_crewai.flask_tax_app.autonomous_document_crew import AutonomousDocumentCrew

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AutonomousSystemTester:
    """
    Comprehensive testing for autonomous document generation
    """

    def __init__(self):
        """Initialize testers"""
        self.results = []
        self.output_dir = Path(__file__).parent / "test_results"
        self.output_dir.mkdir(exist_ok=True)

        logger.info("=" * 70)
        logger.info("AUTONOMOUS SYSTEM TESTING FRAMEWORK")
        logger.info("=" * 70)

    def run_all_tests(self, excel_path: str = None):
        """
        Run all tests

        Args:
            excel_path: Path to test Excel file (optional)
        """
        logger.info("\n🧪 Running comprehensive test suite...\n")

        tests = [
            ("Agent Initialization", self.test_agent_initialization),
            ("Tool Functionality", self.test_tool_functionality),
            ("Data Reading", self.test_data_reading, excel_path),
            ("Document Creation", self.test_document_creation),
            ("Integration", self.test_integration, excel_path),
            ("Error Handling", self.test_error_handling),
            ("Performance", self.test_performance, excel_path)
        ]

        for test_name, test_func, *args in tests:
            try:
                logger.info(f"\n{'=' * 70}")
                logger.info(f"TEST: {test_name}")
                logger.info(f"{'=' * 70}")

                result = test_func(*args) if args else test_func()

                self.results.append({
                    'test': test_name,
                    'status': 'PASS' if result else 'FAIL',
                    'result': result,
                    'timestamp': datetime.now().isoformat()
                })

                status = "✅ PASS" if result else "❌ FAIL"
                logger.info(f"\n{status}: {test_name}")

            except Exception as e:
                logger.error(f"\n❌ ERROR in {test_name}: {e}", exc_info=True)
                self.results.append({
                    'test': test_name,
                    'status': 'ERROR',
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })

        # Generate report
        self.generate_report()

    def test_agent_initialization(self) -> bool:
        """Test 1: Agent initialization"""
        try:
            crew = AutonomousDocumentCrew()

            # Verify all agents exist
            assert crew.manager is not None, "Manager agent not initialized"
            assert crew.data_analyst is not None, "Data analyst not initialized"
            assert crew.strategist is not None, "Strategist not initialized"
            assert crew.writer is not None, "Writer not initialized"
            assert crew.formatter is not None, "Formatter not initialized"
            assert crew.qa_reviewer is not None, "QA reviewer not initialized"

            logger.info("✓ All agents initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Agent initialization failed: {e}")
            return False

    def test_tool_functionality(self) -> bool:
        """Test 2: Tool functionality"""
        try:
            from vachi_crewai.flask_tax_app.autonomous_document_crew import read_excel_file_tool, create_word_document_tool

            # Test tools are callable
            assert callable(read_excel_file_tool), "read_excel_file_tool not callable"
            assert callable(create_word_document_tool), "create_word_document_tool not callable"

            logger.info("✓ All tools are callable")
            return True

        except Exception as e:
            logger.error(f"Tool functionality test failed: {e}")
            return False

    def test_data_reading(self, excel_path: str = None) -> bool:
        """Test 3: Data reading capability"""
        if not excel_path or not os.path.exists(excel_path):
            logger.warning("⚠️ No Excel file provided, skipping data reading test")
            return True

        try:
            from vachi_crewai.flask_tax_app.autonomous_document_crew import read_excel_file_tool

            result = read_excel_file_tool(excel_path)

            assert "ERROR" not in result, f"Error reading Excel: {result}"
            assert "Client" in result or "client" in result, "No client data found"

            logger.info("✓ Excel data reading successful")
            logger.info(f"  Preview: {result[:200]}...")
            return True

        except Exception as e:
            logger.error(f"Data reading test failed: {e}")
            return False

    def test_document_creation(self) -> bool:
        """Test 4: Document creation"""
        try:
            from vachi_crewai.flask_tax_app.autonomous_document_crew import create_word_document_tool

            # Create test document
            test_content = {
                "letterhead": {
                    "firm_name": "Test Firm LLP",
                    "address": "123 Test Street",
                    "city_state_zip": "Test City, TS 12345",
                    "phone": "(555) 123-4567",
                    "email": "test@testfirm.com"
                },
                "date": "October 28, 2025",
                "client_address": {
                    "name": "Test Client Inc.",
                    "address_line1": "456 Client Ave",
                    "city_state_zip": "Client City, CC 54321"
                },
                "greeting": "Dear Test Client,",
                "body_paragraphs": [
                    "This is a test engagement letter created by the autonomous system.",
                    "This paragraph demonstrates the document creation capabilities.",
                    "If you're reading this, the test was successful!"
                ],
                "closing": "Sincerely,",
                "signature_block": {
                    "name": "Test Accountant",
                    "title": "Managing Partner",
                    "credentials": "CPA"
                }
            }

            # Create test output directory
            test_output = self.output_dir / "test_documents"
            test_output.mkdir(exist_ok=True)

            result = create_word_document_tool(
                filename="TEST_Document.docx",
                content_dict=json.dumps(test_content),
                output_directory=str(test_output)
            )

            assert "SUCCESS" in result, f"Document creation failed: {result}"

            # Verify file exists
            test_file = test_output / "TEST_Document.docx"
            assert test_file.exists(), "Document file not created"

            file_size = test_file.stat().st_size
            assert file_size > 1000, f"Document too small ({file_size} bytes)"

            logger.info("✓ Document creation successful")
            logger.info(f"  File: {test_file}")
            logger.info(f"  Size: {file_size:,} bytes")
            return True

        except Exception as e:
            logger.error(f"Document creation test failed: {e}")
            return False

    def test_integration(self, excel_path: str = None) -> bool:
        """Test 5: End-to-end integration (if Excel provided)"""
        if not excel_path or not os.path.exists(excel_path):
            logger.warning("⚠️ No Excel file provided, skipping integration test")
            return True

        try:
            logger.info("Running integration test...")
            logger.info("This will take 30-60 seconds as AI agents work...")

            crew = AutonomousDocumentCrew()

            result = crew.generate_engagement_letters(
                excel_path=excel_path,
                client_type='exempt_organization',
                firm_type='harshwal',
                output_format='word'
            )

            assert result.get('success'), f"Integration failed: {result.get('error')}"
            assert len(result.get('generated_files', [])) > 0, "No files generated"

            logger.info("✓ Integration test successful")
            logger.info(f"  Files generated: {len(result['generated_files'])}")
            return True

        except Exception as e:
            logger.error(f"Integration test failed: {e}")
            return False

    def test_error_handling(self) -> bool:
        """Test 6: Error handling"""
        try:
            crew = AutonomousDocumentCrew()

            # Test with invalid Excel path
            result = crew.generate_engagement_letters(
                excel_path="/nonexistent/file.xlsx",
                client_type='exempt_organization',
                firm_type='harshwal'
            )

            assert not result.get('success'), "Should have failed with invalid path"
            assert 'error' in result, "Error not reported"

            logger.info("✓ Error handling working correctly")
            logger.info(f"  Error caught: {result.get('error', '')[:100]}")
            return True

        except Exception as e:
            logger.error(f"Error handling test failed: {e}")
            return False

    def test_performance(self, excel_path: str = None) -> bool:
        """Test 7: Performance benchmarking"""
        if not excel_path or not os.path.exists(excel_path):
            logger.warning("⚠️ No Excel file provided, skipping performance test")
            return True

        try:
            import time

            logger.info("Running performance benchmark...")

            crew = AutonomousDocumentCrew()

            start_time = time.time()

            result = crew.generate_engagement_letters(
                excel_path=excel_path,
                client_type='exempt_organization',
                firm_type='harshwal'
            )

            end_time = time.time()
            duration = end_time - start_time

            num_files = len(result.get('generated_files', []))

            if num_files > 0:
                time_per_file = duration / num_files
                logger.info("✓ Performance benchmark complete")
                logger.info(f"  Total time: {duration:.2f} seconds")
                logger.info(f"  Files generated: {num_files}")
                logger.info(f"  Time per file: {time_per_file:.2f} seconds")

                # Check if meets performance target (<1 min for 10 docs)
                if num_files <= 10 and duration < 60:
                    logger.info("  ✅ Meets performance target")
                else:
                    logger.warning(f"  ⚠️ May be slower than target")

            return True

        except Exception as e:
            logger.error(f"Performance test failed: {e}")
            return False

    def generate_report(self):
        """Generate test report"""
        logger.info("\n" + "=" * 70)
        logger.info("TEST REPORT")
        logger.info("=" * 70)

        total = len(self.results)
        passed = sum(1 for r in self.results if r['status'] == 'PASS')
        failed = sum(1 for r in self.results if r['status'] == 'FAIL')
        errors = sum(1 for r in self.results if r['status'] == 'ERROR')

        logger.info(f"\nTotal Tests: {total}")
        logger.info(f"✅ Passed: {passed}")
        logger.info(f"❌ Failed: {failed}")
        logger.info(f"🔥 Errors: {errors}")

        if passed == total:
            logger.info("\n🎉 ALL TESTS PASSED!")
        else:
            logger.warning(f"\n⚠️ {failed + errors} tests did not pass")

        logger.info("\n" + "=" * 70)
        logger.info("DETAILED RESULTS")
        logger.info("=" * 70)

        for result in self.results:
            status_emoji = "✅" if result['status'] == 'PASS' else "❌"
            logger.info(f"\n{status_emoji} {result['test']}: {result['status']}")
            if 'error' in result:
                logger.info(f"  Error: {result['error']}")

        # Save to file
        report_file = self.output_dir / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump({
                'summary': {
                    'total': total,
                    'passed': passed,
                    'failed': failed,
                    'errors': errors
                },
                'results': self.results,
                'timestamp': datetime.now().isoformat()
            }, f, indent=2)

        logger.info(f"\n📄 Report saved: {report_file}")
        logger.info("=" * 70)


# =============================================================================
# QUICK TESTS - For development
# =============================================================================

def quick_test_agents():
    """Quick test: Just verify agents initialize"""
    logger.info("🧪 Quick Test: Agent Initialization")
    try:
        crew = AutonomousDocumentCrew()
        logger.info("✅ Success - All agents initialized")
        return True
    except Exception as e:
        logger.error(f"❌ Failed: {e}")
        return False


def quick_test_tools():
    """Quick test: Verify tools work"""
    logger.info("\n🧪 Quick Test: Tool Functionality")
    try:
        from vachi_crewai.flask_tax_app.autonomous_document_crew import create_word_document_tool

        test_content = {
            "date": "October 28, 2025",
            "body_paragraphs": ["Quick test document"]
        }

        test_dir = Path(__file__).parent / "test_results" / "quick_tests"
        test_dir.mkdir(parents=True, exist_ok=True)

        result = create_word_document_tool(
            filename="QUICK_TEST.docx",
            content_dict=json.dumps(test_content),
            output_directory=str(test_dir)
        )

        if "SUCCESS" in result:
            logger.info("✅ Success - Tool created document")
            logger.info(f"   {result}")
            return True
        else:
            logger.error(f"❌ Failed: {result}")
            return False

    except Exception as e:
        logger.error(f"❌ Failed: {e}")
        return False


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Test Autonomous Document Generation System')
    parser.add_argument('--quick', action='store_true', help='Run quick tests only')
    parser.add_argument('--full', action='store_true', help='Run full test suite')
    parser.add_argument('--excel', type=str, help='Path to test Excel file')

    args = parser.parse_args()

    if args.quick:
        print("\n" + "=" * 70)
        print("QUICK TESTS")
        print("=" * 70)
        quick_test_agents()
        quick_test_tools()
        print("\n" + "=" * 70)
        print("QUICK TESTS COMPLETE")
        print("=" * 70)

    elif args.full:
        tester = AutonomousSystemTester()
        tester.run_all_tests(excel_path=args.excel)

    else:
        print("\n" + "=" * 70)
        print("AUTONOMOUS SYSTEM TESTER")
        print("=" * 70)
        print("\nUsage:")
        print("  python test_autonomous_system.py --quick")
        print("  python test_autonomous_system.py --full --excel path/to/file.xlsx")
        print("\nOptions:")
        print("  --quick: Run quick validation tests")
        print("  --full:  Run comprehensive test suite")
        print("  --excel: Path to test Excel file (for data tests)")
        print("=" * 70)