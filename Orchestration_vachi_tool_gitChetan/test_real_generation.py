"""
Test Script - Verify Real Document Generation
"""

import os
import sys
from pathlib import Path

# Add project to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.tax_tools import EngagementLetterGeneratorTool


def test_engagement_letters():
    """Test engagement letter generation with real processor"""
    print("\n" + "=" * 70)
    print("TESTING ENGAGEMENT LETTER GENERATION")
    print("=" * 70)

    # YOU MUST UPDATE THESE PATHS TO YOUR ACTUAL FILES
    excel_path = r"C:\Users\vanshita.sharma\Downloads\Input File For EL Generation - Other.xlsx"

    if not os.path.exists(excel_path):
        print(f"\n❌ ERROR: Excel file not found at: {excel_path}")
        print("\n💡 UPDATE THE excel_path VARIABLE IN THIS SCRIPT TO YOUR ACTUAL FILE")
        return

    try:
        tool = EngagementLetterGeneratorTool()

        result = tool.generate_engagement_letters(
            excel_path=excel_path,
            client_type='business',  # or 'individual' or 'exempt_organization'
            firm_type='bluearrow',  # or 'harshwal'
            output_format='word'  # or 'pdf'
        )

        print("\n" + "=" * 70)
        print("✅ TEST SUCCESSFUL")
        print("=" * 70)
        print(f"\nGenerated {len(result['generated_files'])} files")
        print(f"Output directory: {result['output_directory']}")

        # Open output folder
        import subprocess
        import platform

        output_dir = result['output_directory']
        if platform.system() == 'Windows':
            os.startfile(output_dir)
        elif platform.system() == 'Darwin':
            subprocess.run(['open', output_dir])
        else:
            subprocess.run(['xdg-open', output_dir])

        print(f"\n📁 Opened output folder")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_engagement_letters()