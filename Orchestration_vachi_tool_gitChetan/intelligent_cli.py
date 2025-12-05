"""
CLI Interface for Intelligent Orchestration
Natural language prompts → AI analysis → Automatic execution
"""

import sys
from pathlib import Path

from vachi_crewai.flask_tax_app.intelligent_orchestrator import IntelligentOrchestrator


def interactive_mode():
    """Interactive mode - user provides prompts and context"""

    print("\n" + "=" * 70)
    print("INTELLIGENT TAX WORKFLOW ORCHESTRATION")
    print("=" * 70)
    print("\n💡 Describe what you want in natural language!")
    print("   The AI will understand and execute the right workflow.\n")

    orchestrator = IntelligentOrchestrator()

    while True:
        print("\n" + "=" * 70)
        print("EXAMPLES:")
        print("  • 'Generate tax package for ABC Nonprofit, preliminary draft'")
        print("  • 'Create engagement letters for clients in my Excel'")
        print("  • 'Do everything for XYZ Corp - tax and engagement letter'")
        print("=" * 70)

        # Get prompt
        prompt = input("\n📝 What do you want to do? (or 'quit' to exit): ").strip()

        if prompt.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break

        if not prompt:
            print("⚠️ Please provide a prompt")
            continue

        # Gather context
        print("\n" + "-" * 70)
        print("CONTEXT (provide file paths and details)")
        print("-" * 70)

        context = {}

        # Client name
        client_name = input("\nClient Name (press Enter to skip): ").strip()
        if client_name:
            context['client_name'] = client_name

        # Excel file(s)
        print("\n💡 Tip: For complete workflow, provide both tax and engagement Excel files")

        excel_path = input("\nExcel File Path (or Tax Package Excel): ").strip()
        if excel_path:
            excel_path = excel_path.strip('"').strip("'")
            if Path(excel_path).exists():
                # Determine if this should be tax_excel_path or excel_path
                if 'both' in prompt.lower() or 'everything' in prompt.lower() or 'complete' in prompt.lower():
                    context['tax_excel_path'] = excel_path

                    # Ask for engagement Excel too
                    engagement_excel = input("Engagement Letter Excel: ").strip()
                    if engagement_excel:
                        engagement_excel = engagement_excel.strip('"').strip("'")
                        if Path(engagement_excel).exists():
                            context['engagement_excel_path'] = engagement_excel
                        else:
                            print(f"⚠️ File not found: {engagement_excel}")
                else:
                    context['excel_path'] = excel_path
            else:
                print(f"⚠️ File not found: {excel_path}")

        # Client type (for engagement letters)
        if 'engagement' in prompt.lower() or 'letter' in prompt.lower() or 'both' in prompt.lower() or 'everything' in prompt.lower():
            print("\nClient Type:")
            print("  1. Exempt Organization (Nonprofit)")
            print("  2. Individual")
            print("  3. Business")
            type_choice = input("Choose (1-3, or press Enter to let AI decide): ").strip()

            if type_choice:
                client_types = {
                    '1': 'exempt_organization',
                    '2': 'individual',
                    '3': 'business'
                }
                if type_choice in client_types:
                    context['client_type'] = client_types[type_choice]

            # Firm type
            print("\nFirm:")
            print("  1. Harshwal")
            print("  2. Bluearrow")
            firm_choice = input("Choose (1-2, or press Enter to let AI decide): ").strip()

            if firm_choice:
                firm_types = {'1': 'harshwal', '2': 'bluearrow'}
                if firm_choice in firm_types:
                    context['firm_type'] = firm_types[firm_choice]

        # Tax year
        tax_year = input("\nTax Year (press Enter for current year): ").strip()
        if tax_year:
            context['tax_year'] = tax_year

        # Confirm
        print("\n" + "=" * 70)
        print("READY TO EXECUTE")
        print("=" * 70)
        print(f"\nPrompt: {prompt}")
        print(f"Context: {list(context.keys())}")

        confirm = input("\nProceed? (yes/no): ").strip().lower()
        if confirm not in ['yes', 'y']:
            print("Cancelled")
            continue

        # Execute!
        try:
            result = orchestrator.process_prompt(prompt, context)

            if result.get('success'):
                print("\n" + "=" * 70)
                print("🎉 SUCCESS!")
                print("=" * 70)
            else:
                print("\n" + "=" * 70)
                print("❌ FAILED")
                print("=" * 70)
                if result.get('error') == 'missing_parameters':
                    print(f"\n{result.get('message')}")

        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()

        # Continue?
        another = input("\n\nProcess another request? (yes/no): ").strip().lower()
        if another not in ['yes', 'y']:
            print("Goodbye!")
            break


def quick_mode():
    """Quick mode - single command execution"""

    print("\n" + "=" * 70)
    print("QUICK MODE")
    print("=" * 70)

    import argparse

    parser = argparse.ArgumentParser(description='Intelligent Tax Workflow Orchestration')
    parser.add_argument('prompt', help='What you want to do (natural language)')
    parser.add_argument('--client', help='Client name')
    parser.add_argument('--excel', help='Excel file path')
    parser.add_argument('--tax-excel', help='Tax package Excel (for complete workflow)')
    parser.add_argument('--engagement-excel', help='Engagement letter Excel (for complete workflow)')
    parser.add_argument('--client-type', choices=['exempt_organization', 'individual', 'business'])
    parser.add_argument('--firm', choices=['harshwal', 'bluearrow'])
    parser.add_argument('--year', help='Tax year')

    args = parser.parse_args(sys.argv[2:])  # Skip script name and 'quick'

    context = {}
    if args.client:
        context['client_name'] = args.client
    if args.excel:
        context['excel_path'] = args.excel
    if args.tax_excel:
        context['tax_excel_path'] = args.tax_excel
    if args.engagement_excel:
        context['engagement_excel_path'] = args.engagement_excel
    if args.client_type:
        context['client_type'] = args.client_type
    if args.firm:
        context['firm_type'] = args.firm
    if args.year:
        context['tax_year'] = args.year

    orchestrator = IntelligentOrchestrator()
    result = orchestrator.process_prompt(args.prompt, context)

    if result.get('success'):
        print("\n✅ Success!")
        sys.exit(0)
    else:
        print("\n❌ Failed!")
        sys.exit(1)


def main():
    """Main entry point"""

    if len(sys.argv) > 1 and sys.argv[1] == 'quick':
        quick_mode()
    else:
        interactive_mode()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted. Goodbye!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()