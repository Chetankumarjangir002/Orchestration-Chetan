"""
Complete Tax Processing Tools - PRODUCTION VERSION
Both Engagement Letters AND Tax Packages
"""

import os
import sys
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import REAL sophisticated utilities
# From TAXELGENERATOR (for engagement letters)
from utils.document_processor import FinalDocumentProcessor
from utils.pdf_generator import PDFGenerator
from utils.excel_processor import ExcelProcessor as EngagementLetterExcelProcessor

# From TAX_PACKAGE_GENERATOR (for tax package cover letters)
from utils.cover_letter_excel_processor import ExcelProcessor as CoverLetterExcelProcessor
from utils.document_generator import DocumentGenerator
from utils.pdf_processor import FixedPDFProcessor
from utils.helper_functions import format_client_name

# Import output directory configuration
from config.paths import (
    get_output_path,
    TAX_PACKAGE_DIR,
    ENGAGEMENT_LETTERS_DIR,
    get_dated_subdirectory,
    ensure_output_directories
)

logger = logging.getLogger(__name__)


class EngagementLetterGeneratorTool:
    """
    PRODUCTION Engagement Letter Generator
    Uses FinalDocumentProcessor with all sophisticated features
    """

    def __init__(self):
        """Initialize with REAL processors"""
        ensure_output_directories()

        self.excel_processor = EngagementLetterExcelProcessor()
        self.doc_processor = FinalDocumentProcessor()
        self.pdf_generator = PDFGenerator()

        # Template paths - relative to project root
        self.template_dir = PROJECT_ROOT / "templates"

        logger.info("=" * 70)
        logger.info("ENGAGEMENT LETTER GENERATOR - PRODUCTION VERSION")
        logger.info(f"Template directory: {self.template_dir}")
        logger.info(f"Output directory: {ENGAGEMENT_LETTERS_DIR}")
        logger.info(f"PDF conversion: {'ENABLED' if self.pdf_generator.is_pdf_conversion_available() else 'DISABLED'}")
        logger.info("=" * 70)

    def generate_engagement_letters(
            self,
            excel_path: str,
            client_type: str,
            firm_type: str,
            output_format: str = 'word'
    ) -> Dict[str, Any]:
        """
        Generate engagement letters using REAL sophisticated processing
        """
        try:
            logger.info("=" * 70)
            logger.info("STARTING ENGAGEMENT LETTER GENERATION")
            logger.info("=" * 70)
            logger.info(f"Excel file: {excel_path}")
            logger.info(f"Client type: {client_type}")
            logger.info(f"Firm: {firm_type}")
            logger.info(f"Output format: {output_format}")

            # Validate inputs
            if not os.path.exists(excel_path):
                raise FileNotFoundError(f"Excel file not found: {excel_path}")

            # Get template path
            template_filename = f"{client_type}_template.docx"
            template_path = self.template_dir / template_filename

            if not template_path.exists():
                raise FileNotFoundError(f"Template not found: {template_path}")

            logger.info(f"✓ Using template: {template_path}")

            # Process Excel file
            logger.info("\nProcessing Excel file...")
            clients_data = self.excel_processor.process_excel_file(
                str(excel_path),
                client_type
            )

            logger.info(f"✓ Found {len(clients_data)} valid clients")

            # Create output directory
            batch_folder = get_dated_subdirectory(
                ENGAGEMENT_LETTERS_DIR,
                f"EL_{firm_type}_{client_type}"
            )

            logger.info(f"✓ Output directory: {batch_folder}")

            result = {
                'firm_type': firm_type,
                'client_type': client_type,
                'output_directory': str(batch_folder),
                'generated_files': [],
                'errors': [],
                'warnings': []
            }

            # Generate letters
            logger.info("\n" + "=" * 70)
            logger.info("GENERATING ENGAGEMENT LETTERS")
            logger.info("=" * 70)

            for i, client_data in enumerate(clients_data, 1):
                client_name = client_data.get('Client Name', client_data.get('Client_Name', 'Unknown'))
                logger.info(f"\n[{i}/{len(clients_data)}] Processing: {client_name}")

                try:
                    # Create safe filename
                    safe_name = self._create_safe_filename(client_name)
                    filename = f"EL_{safe_name}_{datetime.now().strftime('%Y%m%d')}.docx"
                    output_path = batch_folder / filename

                    # Generate using REAL FinalDocumentProcessor
                    self.doc_processor.process_document(
                        template_path=str(template_path),
                        client_data=client_data,
                        firm_type=firm_type,
                        output_path=str(output_path)
                    )

                    # Verify file created
                    if not output_path.exists():
                        raise FileNotFoundError(f"Document was not created: {output_path}")

                    file_size = output_path.stat().st_size
                    logger.info(f"  ✓ Generated DOCX: {file_size:,} bytes")

                    file_info = {
                        'client_name': client_name,
                        'path': str(output_path),
                        'format': 'word',
                        'size': file_size
                    }

                    # Convert to PDF if requested
                    if output_format == 'pdf' and self.pdf_generator.is_pdf_conversion_available():
                        pdf_filename = filename.replace('.docx', '.pdf')
                        pdf_path = batch_folder / pdf_filename

                        logger.info(f"  → Converting to PDF...")

                        if self.pdf_generator.convert_docx_to_pdf(str(output_path), str(pdf_path)):
                            os.remove(str(output_path))
                            file_info['path'] = str(pdf_path)
                            file_info['format'] = 'pdf'
                            file_info['size'] = pdf_path.stat().st_size
                            logger.info(f"  ✓ Converted to PDF: {file_info['size']:,} bytes")
                        else:
                            logger.warning(f"  ⚠️ PDF conversion failed, kept DOCX")

                    result['generated_files'].append(file_info)
                    logger.info(f"  ✅ SUCCESS")

                except Exception as e:
                    error_msg = f"Failed for {client_name}: {str(e)}"
                    result['errors'].append(error_msg)
                    logger.error(f"  ❌ {error_msg}", exc_info=True)

            # Create manifest
            manifest_path = self._create_manifest(batch_folder, result, firm_type, client_type)
            result['manifest_path'] = str(manifest_path)

            # Final summary
            logger.info("\n" + "=" * 70)
            logger.info("GENERATION COMPLETE")
            logger.info("=" * 70)
            logger.info(f"✓ Successfully generated: {len(result['generated_files'])} letters")
            logger.info(f"✓ Output directory: {result['output_directory']}")

            if result['errors']:
                logger.warning(f"⚠️ Errors: {len(result['errors'])}")

            logger.info("=" * 70)

            return result

        except Exception as e:
            logger.error(f"Critical error: {e}", exc_info=True)
            raise

    def _create_safe_filename(self, name: str) -> str:
        """Create safe filename"""
        safe = name.replace(' ', '_').replace(',', '').replace('.', '')
        safe = ''.join(c for c in safe if c.isalnum() or c == '_')
        return safe[:50]

    def _create_manifest(self, batch_folder, result, firm_type, client_type):
        """Create manifest file"""
        manifest_path = batch_folder / "MANIFEST.txt"

        with open(manifest_path, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("ENGAGEMENT LETTERS - BATCH MANIFEST\n")
            f.write("=" * 70 + "\n\n")

            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Firm: {firm_type.title()}\n")
            f.write(f"Client Type: {client_type.replace('_', ' ').title()}\n\n")

            f.write(f"Total Files: {len(result['generated_files'])}\n")

            f.write("\n" + "=" * 70 + "\n")
            f.write("GENERATED FILES\n")
            f.write("=" * 70 + "\n\n")

            for i, file_info in enumerate(result['generated_files'], 1):
                f.write(f"{i}. {file_info['client_name']}\n")
                f.write(f"   Path: {file_info['path']}\n\n")

            if result['errors']:
                f.write("\n" + "=" * 70 + "\n")
                f.write("ERRORS\n")
                f.write("=" * 70 + "\n\n")
                for error in result['errors']:
                    f.write(f"❌ {error}\n")

        return manifest_path


class TaxPackageGeneratorTool:
    """
    PRODUCTION Tax Package Generator
    Cover letters + PDF form processing
    """

    def __init__(self):
        ensure_output_directories()
        self.cover_letter_processor = CoverLetterExcelProcessor()  # ← Correct one
        self.doc_generator = DocumentGenerator()
        self.pdf_processor = FixedPDFProcessor()

        logger.info("=" * 70)
        logger.info("TAX PACKAGE GENERATOR - PRODUCTION VERSION")
        logger.info(f"Output directory: {TAX_PACKAGE_DIR}")
        logger.info(f"PDF available: {self.doc_generator.is_pdf_available()}")
        logger.info("=" * 70)

    def generate_cover_letter(
            self,
            excel_path: str,
            client_name: str,
            draft_type: str,
            tax_year: str,
            output_format: str = 'both'
    ) -> Dict[str, Any]:
        """Generate tax package cover letter"""
        try:
            logger.info("=" * 70)
            logger.info("GENERATING TAX PACKAGE COVER LETTER")
            logger.info("=" * 70)
            logger.info(f"Client: {client_name}")
            logger.info(f"Draft: {draft_type}")
            logger.info(f"Tax Year: {tax_year}")

            # Format client name properly
            formatted_client_name = format_client_name(client_name)

            # Process Excel to get cover letter data
            cover_data = self.cover_letter_processor.process_excel(
                excel_path, formatted_client_name, draft_type, tax_year
            )

            # Create output directory
            client_folder = get_dated_subdirectory(
                TAX_PACKAGE_DIR,
                formatted_client_name.replace(" ", "_")
            )

            result = {
                'client_name': formatted_client_name,
                'draft_type': draft_type,
                'files': {}
            }

            # Generate DOCX
            logger.info("\nGenerating DOCX cover letter...")
            docx_temp = self.doc_generator.generate_docx(cover_data, formatted_client_name)

            docx_filename = f"{formatted_client_name.replace(' ', '_')}_Cover_Letter_{datetime.now().strftime('%Y%m%d')}.docx"
            docx_path = client_folder / docx_filename

            import shutil
            shutil.copy(docx_temp, str(docx_path))
            os.remove(docx_temp)

            result['files']['docx'] = str(docx_path)
            logger.info(f"  ✓ DOCX: {docx_path}")

            # Generate PDF if requested
            if output_format in ['pdf', 'both'] and self.doc_generator.is_pdf_available():
                logger.info("\nGenerating PDF cover letter...")
                pdf_temp = self.doc_generator.generate_pdf(cover_data, formatted_client_name)

                pdf_filename = f"{formatted_client_name.replace(' ', '_')}_Cover_Letter_{datetime.now().strftime('%Y%m%d')}.pdf"
                pdf_path = client_folder / pdf_filename

                shutil.copy(pdf_temp, str(pdf_path))
                os.remove(pdf_temp)

                result['files']['pdf'] = str(pdf_path)
                logger.info(f"  ✓ PDF: {pdf_path}")

            logger.info("\n" + "=" * 70)
            logger.info("COVER LETTER GENERATION COMPLETE")
            logger.info("=" * 70)

            return result

        except Exception as e:
            logger.error(f"Error generating cover letter: {e}", exc_info=True)
            raise

    def process_tax_forms(
            self,
            form_paths: Dict[str, str],
            client_name: str,
            draft_type: str,
            completion_date: str,
            signature_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process PDF tax forms with headers, signatures, redactions"""
        try:
            logger.info("=" * 70)
            logger.info("PROCESSING TAX FORMS")
            logger.info("=" * 70)

            formatted_client_name = format_client_name(client_name)

            # Create output directory
            client_folder = get_dated_subdirectory(
                TAX_PACKAGE_DIR,
                formatted_client_name.replace(" ", "_")
            )

            result = {
                'client_name': formatted_client_name,
                'processed_forms': {}
            }

            # Process each form
            for form_type, input_path in form_paths.items():
                if not os.path.exists(input_path):
                    logger.warning(f"  ⚠️ Form not found: {form_type} at {input_path}")
                    continue

                logger.info(f"\nProcessing {form_type}...")

                # Generate output filename
                output_filename = self.pdf_processor.generate_filename(
                    formatted_client_name.replace(' ', '_'),
                    draft_type,
                    form_type,
                    completion_date
                )

                output_path = client_folder / output_filename

                # Process the PDF
                success = self.pdf_processor.process_pdf(
                    input_path=input_path,
                    output_path=str(output_path),
                    draft_type=draft_type,
                    client_name=formatted_client_name,
                    form_type=form_type,
                    completion_date_str=completion_date,
                    signature_path=signature_path
                )

                if success:
                    result['processed_forms'][form_type] = str(output_path)
                    logger.info(f"  ✓ {form_type}: {output_path}")
                else:
                    logger.error(f"  ❌ Failed to process {form_type}")

            logger.info("\n" + "=" * 70)
            logger.info("TAX FORM PROCESSING COMPLETE")
            logger.info("=" * 70)

            return result

        except Exception as e:
            logger.error(f"Error processing tax forms: {e}", exc_info=True)
            raise


# Convenience functions
def generate_engagement_letters_batch(
        excel_path: str,
        client_type: str,
        firm_type: str,
        output_format: str = 'word'
) -> Dict[str, Any]:
    """Direct function to generate engagement letters"""
    tool = EngagementLetterGeneratorTool()
    return tool.generate_engagement_letters(
        excel_path=excel_path,
        client_type=client_type,
        firm_type=firm_type,
        output_format=output_format
    )


def generate_tax_package(
        client_name: str,
        excel_path: str,
        draft_type: str,
        tax_year: str,
        completion_date: str,
        form_paths: Optional[Dict[str, str]] = None,
        signature_path: Optional[str] = None
) -> Dict[str, Any]:
    """Direct function to generate complete tax package"""
    tool = TaxPackageGeneratorTool()

    result = {'client_name': client_name, 'files': {}}

    # Generate cover letter
    cover_result = tool.generate_cover_letter(
        excel_path=excel_path,
        client_name=client_name,
        draft_type=draft_type,
        tax_year=tax_year,
        output_format='both'
    )
    result['files']['cover_letter'] = cover_result['files']

    # Process tax forms if provided
    if form_paths:
        forms_result = tool.process_tax_forms(
            form_paths=form_paths,
            client_name=client_name,
            draft_type=draft_type,
            completion_date=completion_date,
            signature_path=signature_path
        )
        result['files']['tax_forms'] = forms_result['processed_forms']

    return result