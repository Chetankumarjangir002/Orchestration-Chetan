"""
Test Tax Package Generation
"""

import os
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.tax_tools import TaxPackageGeneratorTool


def test_tax_package():
    """Test complete tax package generation"""
    print("\n" + "=" * 70)
    print("TESTING TAX PACKAGE GENERATION")
    print("=" * 70)

    # UPDATE THESE PATHS TO YOUR ACTUAL FILES
    excel_path = r"C:\Users\vanshita.sharma\Downloads\Cover Letter Input file (2).xlsx"  # UPDATE THIS
    client_name = "Sample Nonprofit Organization"  # UPDATE THIS

    # Optional: Tax form PDFs (uncomment and update paths if you have them)
    form_paths = {
        # 'form_990': r"C:\path\to\form_990.pdf",
        # 'form_199': r"C:\path\to\form_199.pdf",
        # 'form_rrf1': r"C:\path\to\form_rrf1.pdf"
    }

    if not os.path.exists(excel_path):
        print(f"\n❌ Excel file not found: {excel_path}")
        print("\n💡 UPDATE excel_path IN THIS SCRIPT")
        return

    try:
        tool = TaxPackageGeneratorTool()

        # Generate cover letter
        print("\nGenerating cover letter...")
        result = tool.generate_cover_letter(
            excel_path=excel_path,
            client_name=client_name,
            draft_type='Preliminary Draft',  # or 'Revised Draft' or 'Final Package'
            tax_year='2024',
            output_format='both'  # generates both DOCX and PDF
        )

        print("\n" + "=" * 70)
        print("✅ TEST SUCCESSFUL")
        print("=" * 70)
        print(f"\nGenerated files:")
        for format_type, path in result['files'].items():
            print(f"  - {format_type.upper()}: {path}")

        # Open folder
        import subprocess
        import platform

        output_dir = str(Path(list(result['files'].values())[0]).parent)
        if platform.system() == 'Windows':
            os.startfile(output_dir)
        elif platform.system() == 'Darwin':
            subprocess.run(['open', output_dir])
        else:
            subprocess.run(['xdg-open', output_dir])

        print(f"\n📁 Opened output folder: {output_dir}")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_tax_package()