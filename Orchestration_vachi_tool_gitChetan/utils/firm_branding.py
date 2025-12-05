import os
import logging
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.shared import qn
import re

logger = logging.getLogger(__name__)

class FirmBrandingProcessor:
    """Handles firm-specific branding application to documents"""

    def __init__(self):
        self.firms_config = {
            'harshwal': {
                'name': 'Harshwal',
                'logo_path': 'static/logos/Harshwal.png',
                'footer_address': '11405 W. Bernardo CT, Suite A, San Diego, CA 92127',
                'website': 'www.harshwal.com',
                'phone': '858.939.0017',
                'closing_signature': 'Sincerely,\n\nHarshwal CPA Team\nHarshwal & Associates'
            },
            'bluearrow': {
                'name': 'Bluearrow',
                'logo_path': 'static/logos/Bluearrows.png',
                'footer_address': '11405 W. Bernardo CT, Suite B, San Diego, CA 92127',
                'website': 'www.bluearrowcpa.com',
                'phone': '858.703.6743',
                'closing_signature': 'Sincerely,\n\nBluearrow CPA Team\nBluearrow Certified Public Accountants'
            }
        }

    def apply_firm_branding(self, doc_path, firm_type, output_path):
        """Apply firm-specific branding to a Word document"""
        if firm_type not in self.firms_config:
            raise ValueError(f"Unknown firm type: {firm_type}")

        firm_config = self.firms_config[firm_type]

        # Open document
        doc = Document(doc_path)

        # Replace firm logo in document body
        self._replace_logo_in_body(doc, firm_config)

        # Replace other firm-specific placeholders in document text
        self._replace_firm_placeholders(doc, firm_config)

        # Apply branding to ALL sections (very important for footers)
        for i, section in enumerate(doc.sections):
            logger.info(f"Processing section {i+1} footer")
            self._brand_footer(section.footer, firm_config)

        # Save branded document
        doc.save(output_path)
        logger.info(f"Applied {firm_config['name']} branding to document: {output_path}")

    def _replace_logo_in_body(self, doc, firm_config):
        """Replace {{FIRM_LOGO}} placeholder in document body with actual logo"""
        logo_path = firm_config['logo_path']

        # Check if logo file exists (with fallback options)
        actual_logo_path = self._find_logo_file(logo_path)

        # Process all paragraphs in the main document
        for paragraph in doc.paragraphs:
            if '{{FIRM_LOGO}}' in paragraph.text:
                logger.info(f"Found logo placeholder in paragraph: '{paragraph.text}'")
                self._replace_paragraph_with_logo(paragraph, actual_logo_path, firm_config)

        # Process tables (in case logo is in a table)
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if '{{FIRM_LOGO}}' in paragraph.text:
                            logger.info(f"Found logo placeholder in table cell: '{paragraph.text}'")
                            self._replace_paragraph_with_logo(paragraph, actual_logo_path, firm_config)

    def _find_logo_file(self, logo_path):
        """Find the actual logo file, trying multiple variations"""
        if os.path.exists(logo_path):
            logger.info(f"Found logo at: {logo_path}")
            return logo_path

        # Try alternative naming conventions
        base_path = os.path.dirname(logo_path)
        filename = os.path.basename(logo_path)

        alternatives = [
            logo_path,
            logo_path.replace('.png', '.jpg'),
            logo_path.replace('.png', '.jpeg'),
            logo_path.replace('Harshwal.png', 'harshwal_logo.png'),
            logo_path.replace('Bluearrows.png', 'bluearrow_logo.png'),
            logo_path.replace('Bluearrows.png', 'Bluearrow.png'),
            os.path.join(base_path, filename.lower()),
            os.path.join(base_path, filename.replace('_', '')),
        ]

        for alt_path in alternatives:
            if os.path.exists(alt_path):
                logger.info(f"Found logo at alternative path: {alt_path}")
                return alt_path

        logger.warning(f"Logo file not found. Tried paths: {alternatives}")
        return None

    def _replace_paragraph_with_logo(self, paragraph, logo_path, firm_config):
        """Replace a paragraph containing logo placeholder with actual logo"""
        # Clear the paragraph
        paragraph.clear()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        if logo_path and os.path.exists(logo_path):
            try:
                # Add logo image
                run = paragraph.add_run()
                run.add_picture(logo_path, width=Inches(2.5))
                logger.info(f"Successfully inserted logo from: {logo_path}")
                return True

            except Exception as e:
                logger.error(f"Error inserting logo image: {str(e)}")

        # Fallback to text-based header
        logger.warning("Using text-based header as fallback")
        run = paragraph.add_run(f"{firm_config['name']} & Associates")
        run.font.name = 'Microsoft Sans Serif'
        run.font.size = Pt(16)
        run.bold = True

        # Add subtitle
        paragraph.add_run().add_break()
        subtitle_run = paragraph.add_run("Certified Public Accountants")
        subtitle_run.font.name = 'Microsoft Sans Serif'
        subtitle_run.font.size = Pt(12)
        subtitle_run.italic = True

        return False

    def _replace_firm_placeholders(self, doc, firm_config):
        """Replace firm-specific placeholders throughout the document"""

        # Create footer text - CRITICAL FIX
        footer_text = f"{firm_config['footer_address']} | {firm_config['website']} | T {firm_config['phone']}"

        placeholder_replacements = {
            '{{FIRM_ADDRESS}}': footer_text,  # This is the key fix
            '{{FIRM_LOGO}}': '',  # Will be handled in _replace_logo_in_body
            '{{CLOSING Statement}}': firm_config['closing_signature'],
            '{{Closing Statement}}': firm_config['closing_signature'],
            '{{CLOSING STATEMENT}}': firm_config['closing_signature'],
        }

        logger.info(f"Replacing firm placeholders: {list(placeholder_replacements.keys())}")

        # Process all paragraphs in main document
        for paragraph in doc.paragraphs:
            self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

        # Process all tables in main document
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

        # Process headers and footers in all sections
        for section in doc.sections:
            # Process header
            for paragraph in section.header.paragraphs:
                self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

            for table in section.header.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

            # Process footer - THIS IS CRITICAL
            for paragraph in section.footer.paragraphs:
                self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

            for table in section.footer.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            self._replace_placeholders_in_paragraph(paragraph, placeholder_replacements)

    def _replace_placeholders_in_paragraph(self, paragraph, replacements):
        """Replace placeholders in a paragraph"""
        original_text = paragraph.text
        new_text = original_text

        for placeholder, replacement in replacements.items():
            if placeholder in new_text:
                new_text = new_text.replace(placeholder, replacement)
                logger.debug(f"Replaced {placeholder} with {replacement}")

        if new_text != original_text:
            # Clear and rebuild paragraph
            paragraph.clear()

            if new_text.strip():  # Only add text if not empty
                # Handle multi-line replacements
                lines = new_text.split('\n')
                for i, line in enumerate(lines):
                    if i > 0:
                        paragraph.add_run().add_break()
                    run = paragraph.add_run(line)
                    run.font.name = 'Microsoft Sans Serif'
                    run.font.size = Pt(11)
                    if 'Team' in line or any(firm in line for firm in ['Harshwal', 'Bluearrow']):
                        run.bold = True

    def _brand_footer(self, footer, firm_config):
        """Add firm contact information to document footer"""
        try:
            logger.info(f"Processing footer for firm: {firm_config['name']}")

            # Create footer text
            footer_text = f"{firm_config['footer_address']} | {firm_config['website']} | T {firm_config['phone']}"

            # Process each paragraph in footer
            for paragraph in footer.paragraphs:
                original_text = paragraph.text

                # Replace FIRM_ADDRESS placeholder if found
                if '{{FIRM_ADDRESS}}' in original_text:
                    new_text = original_text.replace('{{FIRM_ADDRESS}}', footer_text)

                    # Clear paragraph and add new text
                    paragraph.clear()
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                    # Add top border
                    self._add_footer_line(paragraph)

                    # Add footer text
                    run = paragraph.add_run(new_text)
                    run.font.name = 'Microsoft Sans Serif'
                    run.font.size = Pt(9)

                    logger.info(f"Successfully replaced FIRM_ADDRESS in footer")
                    return

            # If no FIRM_ADDRESS placeholder found, add footer to first paragraph
            if footer.paragraphs:
                footer_paragraph = footer.paragraphs[0]
                footer_paragraph.clear()
                footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                # Add top border
                self._add_footer_line(footer_paragraph)

                # Add footer text
                run = footer_paragraph.add_run(footer_text)
                run.font.name = 'Microsoft Sans Serif'
                run.font.size = Pt(9)

            logger.info(f"Successfully applied footer: {footer_text}")

        except Exception as e:
            logger.error(f"Error applying footer branding: {str(e)}")

    def _add_footer_line(self, paragraph):
        """Add a horizontal line above footer text"""
        try:
            # Add border above paragraph
            p = paragraph._p
            pPr = p.get_or_add_pPr()

            # Add top border
            pBdr = OxmlElement('w:pBdr')
            top_border = OxmlElement('w:top')
            top_border.set(qn('w:val'), 'single')
            top_border.set(qn('w:sz'), '6')  # Line thickness
            top_border.set(qn('w:space'), '1')
            top_border.set(qn('w:color'), 'auto')
            pBdr.append(top_border)
            pPr.append(pBdr)

        except Exception as e:
            logger.warning(f"Could not add footer line: {str(e)}")

    def get_firm_info(self, firm_type):
        """Get firm configuration information"""
        return self.firms_config.get(firm_type, {})