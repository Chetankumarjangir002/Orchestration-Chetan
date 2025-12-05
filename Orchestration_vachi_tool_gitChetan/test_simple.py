"""
SIMPLE TEST SCRIPT
==================
Test the autonomous document generation system.

What this does:
1. Checks if API key is set
2. Creates sample Excel file (if needed)
3. Initializes the autonomous crew
4. Generates engagement letters
5. Shows results

Usage:
    python test_simple.py
"""

import os
from pathlib import Path
import logging

# Import the autonomous crew
from vachi_crewai.flask_tax_app.autonomous_document_crew import AutonomousDocumentCrew

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_sample_excel():
    """Create sample Excel file for testing"""
    import pandas as pd

    print("\n📊 Creating sample Excel file...")

    # Sample data
    data = {
        'Date': ['2025-10-29'],
        'Client Name': ['TEST NONPROFIT ORGANIZATION, INC.'],
        'Address': ['123 Test Street\nTestville, CA 12345'],
        'Fiscal Year': ['2024-12-31'],
        'Service 1': ['Form 990 And 199'],
        'Service 2': ['Form RRF-1'],
        'Fee': [1500]
    }

    df = pd.DataFrame(data)

    # Save
    output_dir = Path(__file__).parent / "test_data"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "sample_clients.xlsx"

    df.to_excel(output_path, index=False)

    print(f"✅ Created: {output_path}")
    print(f"   Clients: {len(df)}")
    return str(output_path)


def main():
    """Main test function"""

    print("\n" + "=" * 70)
    print("AUTONOMOUS DOCUMENT GENERATION - TEST")
    print("=" * 70)

    # Step 1: Check API key
    print("\n[1/5] Checking API key...")
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY not found")
        print("\nPlease set it:")
        print("  Windows: set GEMINI_API_KEY=your_key_here")
        print("  Linux:   export GEMINI_API_KEY=your_key_here")
        return
    print(f"✅ API key found: {api_key[:20]}...")

    # Step 2: Get Excel file
    print("\n[2/5] Excel file...")

    # Ask user for Excel path
    excel_input = input("Enter Excel file path (or press Enter to create sample): ").strip()

    if not excel_input:
        excel_path = create_sample_excel()
    else:
        excel_path = excel_input
        if not os.path.exists(excel_path):
            print(f"❌ File not found: {excel_path}")
            return

    print(f"✅ Using: {excel_path}")

    # Step 3: Initialize crew
    print("\n[3/5] Initializing autonomous crew...")
    try:
        crew = AutonomousDocumentCrew()
        print("✅ Crew initialized")
        print("   • Manager Agent")
        print("   • Data Analyst Agent")
        print("   • Content Strategist Agent")
        print("   • Professional Writer Agent")
        print("   • Document Formatter Agent")
        print("   • QA Reviewer Agent")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return

    # Step 4: Generate documents
    print("\n[4/5] Generating engagement letters...")
    print("⏳ This takes 30-60 seconds as AI agents work...")
    print("Please wait...\n")

    try:
        result = crew.generate_engagement_letters(
            excel_path=excel_path,
            client_type='exempt_organization',
            firm_type='harshwal',
            output_format='word'
        )
    except Exception as e:
        print(f"\n❌ Generation failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # Step 5: Show results
    print("\n[5/5] Results...")
    print("=" * 70)

    if result.get('success'):
        print("✅ SUCCESS!")
        print(f"\n📊 Generated {len(result['generated_files'])} file(s):")

        for i, file_info in enumerate(result['generated_files'], 1):
            print(f"\n{i}. {file_info['client_name']}")
            print(f"   📁 {file_info['path']}")
            print(f"   📏 {file_info['size']:,} bytes")

        if result.get('output_directory'):
            print(f"\n📂 All files in: {result['output_directory']}")
    else:
        print("❌ FAILED")
        print(f"\nError: {result.get('error', 'Unknown error')}")

    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()