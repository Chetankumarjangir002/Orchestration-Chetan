import os
import logging
import re
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.shared import qn
from docx.shared import RGBColor

logger = logging.getLogger(__name__)


class FinalDocumentProcessor:
    """
    Complete document processor that handles all three template types correctly
    with proper footer insertion, client name headers, and signature support.
    """

    def __init__(self):
        self.placeholder_pattern = re.compile(r'\{\{([^}]+)\}\}')

        # Firm configurations - updated for granular control over signature lines
        self.firms_config = {
            'harshwal': {
                'name': 'Harshwal & Company, LLP',
                'logo_path': 'static/logos/Harshwal.png',
                'signature_path': 'static/logos/harshwal_signature.png',
                'footer_address': '11405 W. Bernardo CT, Suite A, San Diego, CA 92127',
                'website': 'www.harshwal.com',
                'phone': '858.939.0017',
                'closing_phrase': 'Very truly yours,',
                'firm_name': 'Harshwal & Company, LLP',
                'partner_name': 'Sanwar Harshwal',
                'partner_title': '(Managing Partner)'
            },
            'bluearrow': {
                'name': 'Blue Arrow, CPA',
                'logo_path': 'static/logos/Bluearrows.png',
                'signature_path': 'static/logos/bluearrow_signature.png',
                'footer_address': '11405 W. Bernardo CT, Suite B, San Diego, CA 92127',
                'website': 'www.bluearrowcpa.com',
                'phone': '858.703.6743',
                'closing_phrase': 'Very truly yours,',
                'firm_name': 'Blue Arrow, CPA',
                'partner_name': 'Adi Harshwal',
                'partner_title': '(Managing Partner)'
            }
        }

    def process_document(self, template_path, client_data, firm_type, output_path):
        """
        Main method to process a document completely with signature support
        """
        try:
            if not os.path.exists(template_path):
                raise FileNotFoundError(f"Template file not found: {template_path}")

            if firm_type not in self.firms_config:
                raise ValueError(f"Unknown firm type: {firm_type}")

            # Load document
            doc = Document(template_path)
            firm_config = self.firms_config[firm_type]

            # Step 1: Prepare all data upfront
            processed_data = self._prepare_complete_data(client_data, firm_config)
            processed_data['Firm_Type'] = firm_type
            logger.info(f"Processing document for: {processed_data.get('Client Name', 'Unknown')}")

            # Step 2: Replace all placeholders in the document body FIRST
            self._process_all_body_content(doc, processed_data)

            # Step 3: Process headers for client name and logo on continuation pages
            self._process_all_headers(doc, processed_data)

            # Step 4: Add and format the footer to ALL sections
            self._add_firm_footer_to_all_sections(doc, firm_config)

            # Step 5: Save document first
            doc.save(output_path)

            # Step 6: Reload and add signature (safer approach)
            self._add_signature_post_process(output_path, firm_config)

            logger.info(f"Successfully processed document: {output_path}")

        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            raise

    def _update_paragraph_with_formatted_replacements(self, paragraph, replacements):
        """
        Replaces placeholders in a paragraph by reconstructing it run-by-run
        to allow for specific formatting like bolding.
        """
        if not paragraph.runs:
            # Handle empty paragraphs just in case
            return

        # Get original text and base formatting from the first run as a default
        full_text = paragraph.text
        base_run = paragraph.runs[0]

        font_name = base_run.font.name
        font_size = base_run.font.size
        is_italic = base_run.italic
        # Base bold status is ignored, as we control it per replacement.

        # Create a map for easy lookup of placeholder properties
        replacement_map = {r['placeholder']: r for r in replacements}

        # Create a regex pattern to split the string by all placeholders, keeping them as delimiters
        pattern = re.compile('(' + '|'.join(re.escape(p) for p in replacement_map.keys()) + ')')
        text_parts = pattern.split(full_text)

        # Clear the original paragraph content before rebuilding
        paragraph.clear()

        for part in text_parts:
            if not part:  # re.split can produce empty strings
                continue

            if part in replacement_map:
                # This part is a placeholder. Add its value with specific formatting.
                info = replacement_map[part]
                run = paragraph.add_run(info['value'])

                # Apply base formatting
                if font_name:
                    run.font.name = font_name
                if font_size:
                    run.font.size = font_size
                if is_italic:
                    run.italic = is_italic

                # Apply conditional bold formatting
                if info['bold']:
                    run.bold = True
            else:
                # This part is normal text. Add it with base formatting.
                run = paragraph.add_run(part)

                # Apply base formatting
                if font_name:
                    run.font.name = font_name
                if font_size:
                    run.font.size = font_size
                if is_italic:
                    run.italic = is_italic

    def _add_signature_post_process(self, doc_path, firm_config):
        """
        Add signature and other closing text as a post-processing step
        to ensure proper placement and formatting.
        """
        signature_path = firm_config.get('signature_path', '')

        if not signature_path or not os.path.exists(signature_path):
            logger.warning(f"Signature file not found: {signature_path}")
            return

        try:
            doc = Document(doc_path)

            # Find the paragraph that contains the closing phrase and temporary marker
            closing_paragraph = None
            temp_marker = f"CLOSING_STATEMENT_FOR_{firm_config['name'].upper().replace(' ', '_')}"

            for paragraph in doc.paragraphs:
                if temp_marker in paragraph.text:
                    closing_paragraph = paragraph
                    break

            if closing_paragraph:
                # Clear all runs in the paragraph to replace its content
                closing_paragraph.clear()

                # Insert the firm name, bolded
                firm_name_run = closing_paragraph.add_run(firm_config.get('firm_name', ''))
                firm_name_run.font.name = 'Microsoft Sans Serif'
                firm_name_run.font.size = Pt(11)
                firm_name_run.bold = True

                # Add a new line for the signature image
                closing_paragraph.add_run().add_break()
                closing_paragraph.add_run().add_break()
                closing_paragraph.add_run().add_break()
                closing_paragraph.add_run().add_break()
                closing_paragraph.add_run().add_break()

                # Add the signature image
                try:
                    sig_run = closing_paragraph.add_run()
                    sig_run.add_picture(signature_path, width=Inches(2))
                except Exception as e:
                    logger.warning(f"Failed to insert signature image: {e}")

                # Add a new line for the partner's name
                closing_paragraph.add_run().add_break()

                # Insert the partner's name
                partner_name_run = closing_paragraph.add_run(firm_config.get('partner_name', ''))
                partner_name_run.font.name = 'Microsoft Sans Serif'
                partner_name_run.font.size = Pt(11)

                # Add a new line for the partner's title
                closing_paragraph.add_run().add_break()

                # Insert the partner's title
                partner_title_run = closing_paragraph.add_run(firm_config.get('partner_title', ''))
                partner_title_run.font.name = 'Microsoft Sans Serif'
                partner_title_run.font.size = Pt(11)

                logger.info("Successfully added signature and closing details.")
            else:
                logger.warning("Could not find closing statement placeholder position for signature.")

            doc.save(doc_path)

        except Exception as e:
            logger.error(f"Error in post-processing signature: {str(e)}")
            pass

    # NOTE: The _add_signature_after_closing_OLD method is no longer used, but kept for reference
    # and compatibility with the user's provided file. It is not called by the main method.
    def _add_signature_after_closing_OLD(self, doc, firm_config):
        """
        Add signature image after the closing statement name/title
        """
        signature_path = firm_config.get('signature_path', '')

        # Find the paragraph with closing statement and name
        closing_paragraph_index = -1
        response_paragraph_index = -1

        # Look for the pattern: closing phrase, team name, firm name, then RESPONSE
        for i, paragraph in enumerate(doc.paragraphs):
            text = paragraph.text.strip()

            # Check for RESPONSE section
            if 'RESPONSE:' in text or 'RESPONSE' in text:
                response_paragraph_index = i
                # The signature should go just before this
                if closing_paragraph_index == -1 and i > 0:
                    # Look backwards for the closing signature block
                    for j in range(i - 1, max(0, i - 10), -1):  # Check up to 10 paragraphs back
                        check_text = doc.paragraphs[j].text.strip()
                        # Check for firm name or managing partner text
                        if any(phrase in check_text for phrase in [
                            'Harshwal & Associates',
                            'Bluearrow Certified Public Accountants',
                            'Managing Partner',
                            '(Managing Partner)'
                        ]):
                            closing_paragraph_index = j
                            break
                break

        # If we didn't find it that way, try another approach
        if closing_paragraph_index == -1:
            for i, paragraph in enumerate(doc.paragraphs):
                text = paragraph.text.strip()

                # Look for the closing signature lines
                if any(phrase in text for phrase in ['Harshwal CPA Team', 'Bluearrow CPA Team', 'Harshwal & Associates',
                                                     'Bluearrow Certified Public Accountants', 'Managing Partner']):
                    closing_paragraph_index = i
                    # Don't break - keep updating to get the last occurrence before RESPONSE

                # Stop if we hit RESPONSE
                if 'RESPONSE' in text:
                    break

        # Only add signature if we found the closing position
        if closing_paragraph_index >= 0 and signature_path:
            logger.info(f"Found closing at paragraph {closing_paragraph_index}, will insert signature after it")

            # Check if signature file exists
            if not os.path.exists(signature_path):
                logger.warning(f"Signature file not found: {signature_path}")
                # Try to find signature file with various naming conventions
                base_dir = os.path.dirname(signature_path)
                firm_name = firm_config['name'].lower()

                possible_files = [f"{firm_name}_signature.jpg", f"{firm_name}_signature.png",
                                  f"{firm_name}Signature.jpg", f"{firm_name}Signature.png",
                                  f"{firm_name}-signature.jpg", f"{firm_name}-signature.png", ]

                for filename in possible_files:
                    test_path = os.path.join(base_dir, filename)
                    if os.path.exists(test_path):
                        signature_path = test_path
                        logger.info(f"Found signature at: {test_path}")
                        break

            if os.path.exists(signature_path):
                try:
                    # We need to insert the signature after the closing paragraph
                    # but before the RESPONSE section

                    # Find the target position
                    target_position = closing_paragraph_index + 1

                    # If there's a RESPONSE section, make sure we're inserting before it
                    if response_paragraph_index > closing_paragraph_index:
                        # Insert before RESPONSE but after closing
                        target_position = response_paragraph_index

                    # Create a new paragraph at the target position
                    # We'll use a workaround: add content at the end and track where it should go

                    # Store the paragraphs that come after our insertion point
                    paragraphs_to_move = []
                    if target_position < len(doc.paragraphs):
                        # Store text and formatting of paragraphs that need to be after signature
                        for i in range(target_position, len(doc.paragraphs)):
                            para = doc.paragraphs[i]
                            paragraphs_to_move.append(
                                {'text': para.text, 'style': para.style, 'alignment': para.alignment,
                                 'runs': [(run.text, run.bold, run.italic, run.font.name, run.font.size) for run in
                                          para.runs]})

                        # Clear these paragraphs
                        for i in range(len(doc.paragraphs) - 1, target_position - 1, -1):
                            p = doc.paragraphs[i]._element
                            p.getparent().remove(p)

                    # Now add signature
                    doc.add_paragraph()  # Empty line for spacing
                    sig_paragraph = doc.add_paragraph()
                    sig_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    run = sig_paragraph.add_run()
                    run.add_picture(signature_path, width=Inches(3.0))
                    doc.add_paragraph()  # Empty line after signature

                    # Re-add the moved paragraphs
                    for para_info in paragraphs_to_move:
                        new_para = doc.add_paragraph()
                        new_para.style = para_info['style']
                        new_para.alignment = para_info['alignment']

                        # If there are runs with formatting, recreate them
                        if para_info['runs']:
                            for run_text, is_bold, is_italic, font_name, font_size in para_info['runs']:
                                if run_text:
                                    run = new_para.add_run(run_text)
                                    if is_bold:
                                        run.bold = True
                                    if is_italic:
                                        run.italic = True
                                    if font_name:
                                        run.font.name = font_name
                                    if font_size:
                                        run.font.size = font_size
                        else:
                            # Just add the text if no special formatting
                            if para_info['text']:
                                new_para.add_run(para_info['text'])

                    logger.info("Successfully added signature in correct position")

                except Exception as e:
                    logger.error(f"Error adding signature: {str(e)}")
                    # Don't let signature errors break the document
                    pass
            else:
                logger.error(f"Could not find signature file after trying alternatives")
        else:
            if closing_paragraph_index < 0:
                logger.warning("Could not find closing statement position in document")
            elif not signature_path:
                logger.warning("No signature path configured for this firm")

    def _prepare_complete_data(self, client_data, firm_config):
        """Prepare all data including client and firm information"""
        data = dict(client_data)

        # Format date
        if not data.get('Date'):
            data['Date'] = datetime.now().strftime('%B %d, %Y')
        else:
            date_str = data.get('Date')
            if date_str and '-' in date_str:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    data['Date'] = date_obj.strftime('%B %d, %Y')
                except:
                    pass

        # Handle all name variations
        client_name = data.get('Client_Name') or data.get('Client Name', '')
        if client_name:
            data['Client Name'] = client_name
            data['Client_Name'] = client_name

        # Handle address for individual template
        self._process_address_data(data)

        # Handle fee formatting for all templates
        self._process_fee_data(data)

        # Handle year fields
        if data.get('Tax_Year'):
            data['Tax Year'] = data['Tax_Year']
        if data.get('Fiscal_Year'):
            data['Fiscal Year'] = data['Fiscal_Year']

        # Handle service fields for exempt organization
        if data.get('Service_1'):
            data['Service 1'] = data['Service_1']
        if data.get('Service_2'):
            data['Service 2'] = data['Service_2']

        # Add a simple placeholder for the post-processor to find
        closing_phrase = firm_config.get('closing_phrase', 'Very truly yours,')
        temp_marker = f"CLOSING_STATEMENT_FOR_{firm_config['name'].upper().replace(' ', '_')}"

        data['CLOSING Statement'] = f"{closing_phrase}\n{temp_marker}"
        data['Closing Statement'] = f"{closing_phrase}\n{temp_marker}"
        data['CLOSING STETEMENT'] = f"{closing_phrase}\n{temp_marker}"

        logger.debug(f"Prepared data: {data}")
        return data

    def _process_address_data(self, data):
        """Handle address processing for different template formats"""
        full_address = data.get('Address', '')

        if full_address:
            parts = [p.strip() for p in full_address.split(',')]

            if len(parts) >= 1:
                data['Street Address'] = parts[0]
            if len(parts) >= 2:
                data['City'] = parts[1]
            if len(parts) >= 3:
                state_zip = parts[2].strip()
                state_parts = state_zip.split()
                if len(state_parts) >= 2:
                    data['State'] = ' '.join(state_parts[:-1])
                    data['ZIP Code'] = state_parts[-1]
                else:
                    data['State'] = state_zip
                    data['ZIP Code'] = ''

        elif data.get('Street_Address') or data.get('City'):
            components = []
            if data.get('Street_Address'):
                components.append(data['Street_Address'])
                data['Street Address'] = data['Street_Address']
            if data.get('City'):
                components.append(data['City'])

            state_zip = []
            if data.get('State'):
                state_zip.append(data['State'])
            if data.get('ZIP_Code'):
                state_zip.append(data['ZIP_Code'])
                data['ZIP Code'] = data['ZIP_Code']

            if state_zip:
                components.append(' '.join(state_zip))

            if components:
                data['Address'] = ', '.join(components)

    def _process_fee_data(self, data):
        """Handle fee formatting for all template variations"""
        fee_value = data.get('Fee') or data.get('Fee_Amount', '')
        if fee_value:
            try:
                clean_fee = str(fee_value).replace('$', '').replace(',', '').strip()
                if clean_fee and clean_fee.replace('.', '').isdigit():
                    fee_amount = float(clean_fee)
                    formatted_fee = f"${fee_amount:,.0f}"

                    data['Fee'] = formatted_fee
                    data['Fees'] = formatted_fee
                    data['$ Fees'] = formatted_fee
                    data['Fee_Amount'] = formatted_fee
                else:
                    data['Fee'] = str(fee_value)
                    data['$ Fees'] = str(fee_value)
            except:
                data['Fee'] = str(fee_value)
                data['$ Fees'] = str(fee_value)

    def _process_all_body_content(self, doc, data):
        """
        Process all document content (paragraphs and tables) in the main body.
        Excludes headers and footers to be processed separately.
        """
        for paragraph in doc.paragraphs:
            self._process_paragraph(paragraph, data)

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._process_paragraph(paragraph, data)

    def _process_all_headers(self, doc, data):
        """
        Process all headers to add client name on the left and page number on the right.
        This will apply to all pages after the first page.
        """
        client_name = data.get('Client Name', 'Unknown Client')
        logger.info(f"Structuring headers for client: {client_name}")

        for section in doc.sections:
            # The logic in _add_firm_footer_to_all_sections sets different_first_page_header_footer.
            # Therefore, we only need to modify the primary header (section.header),
            # which applies to all pages *except* the first.
            self._structure_header_with_page_number(section.header, client_name)

    def _structure_header_with_page_number(self, header, client_name):
        """
        Clears the provided header and inserts a 2-column table with
        the client name on the left and page number on the right.
        """
        # Clear existing header content (paragraphs and tables)
        for p in list(header.paragraphs):
            p._element.getparent().remove(p._element)
        for t in list(header.tables):
            t._element.getparent().remove(t._element)

        # Add a 2-column table to the header
        # CHANGED: Increased table width to better span the page
        table = header.add_table(rows=1, cols=2, width=Inches(7.0))
        table.autofit = False
        # CHANGED: Adjusted column widths to push page number to the right
        table.columns[0].width = Inches(6.0)
        table.columns[1].width = Inches(1.0)

        # NEW: Set cell padding/margins to 0
        for cell in table.rows[0].cells:
            tcPr = cell._tc.get_or_add_tcPr()
            tcMar = OxmlElement('w:tcMar')
            left = OxmlElement('w:left')
            left.set(qn('w:w'), '0')
            left.set(qn('w:type'), 'dxa')
            right = OxmlElement('w:right')
            right.set(qn('w:w'), '0')
            right.set(qn('w:type'), 'dxa')
            tcMar.append(left)
            tcMar.append(right)
            tcPr.append(tcMar)

        # Left cell: Client Name
        left_cell = table.cell(0, 0)
        left_cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
        client_para = left_cell.paragraphs[0]
        client_run = client_para.add_run(client_name)
        client_run.font.name = 'Microsoft Sans Serif'
        client_run.font.size = Pt(14)
        client_run.italic = True
        client_run.bold = True  # Add this line
        self._add_bottom_border(client_para)

        # Right cell: Page Number
        right_cell = table.cell(0, 1)
        right_cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
        page_para = right_cell.paragraphs[0]
        page_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        page_text_run = page_para.add_run("Page ")
        page_text_run.font.name = 'Microsoft Sans Serif'
        page_text_run.font.size = Pt(14)

        # Add the dynamic page number field
        self._add_page_number_field(page_para)
        self._add_bottom_border(page_para)

    def _replace_placeholder_in_paragraph(self, paragraph, placeholder, replacement, preserve_formatting=True):
        """
        Replace a placeholder in a paragraph while preserving formatting.
        Returns True if replacement was made, False otherwise.
        """
        # Skip empty paragraphs
        if not paragraph.runs and not paragraph.text:
            return False

        # Build complete text from all runs
        original_text = ""
        run_formats = []

        for run in paragraph.runs:
            run_text = run.text if run.text else ""
            original_text += run_text

            # Store formatting info for each run
            run_formats.append({
                'text': run_text,
                'bold': run.bold,
                'italic': run.italic,
                'underline': run.underline,
                'font_name': run.font.name,
                'font_size': run.font.size,
                'font_color': run.font.color.rgb if run.font.color and run.font.color.rgb else None
            })

        # Check if placeholder exists in the paragraph
        placeholder_found = False
        new_text = original_text

        # Try exact match first
        if placeholder in original_text:
            new_text = original_text.replace(placeholder, replacement)
            placeholder_found = True
        else:
            # Try with various regex patterns to catch variations
            import re

            # Patterns to try (increasingly flexible)
            patterns = [
                # Exact with possible spaces
                (r'\{\{\s*Client\s+Name\s*\}\}', replacement),
                # Case insensitive
                (r'\{\{\s*[Cc]lient\s+[Nn]ame\s*\}\}', replacement),
                # Allow any characters between Client and Name
                (r'\{\{[^}]*[Cc]lient[^}]*[Nn]ame[^}]*\}\}', replacement),
            ]

            for pattern, repl in patterns:
                if re.search(pattern, original_text):
                    new_text = re.sub(pattern, repl, original_text)
                    placeholder_found = True
                    logger.debug(f"Matched pattern: {pattern}")
                    break

        # If placeholder was found and replaced
        if placeholder_found and new_text != original_text:
            # Determine the predominant formatting
            has_italic = any(fmt['italic'] for fmt in run_formats)
            has_bold = any(fmt['bold'] for fmt in run_formats)
            has_underline = any(fmt['underline'] for fmt in run_formats)

            # Get font info from first non-empty run
            font_name = None
            font_size = None
            font_color = None

            for fmt in run_formats:
                if fmt['text'].strip():
                    if not font_name and fmt['font_name']:
                        font_name = fmt['font_name']
                    if not font_size and fmt['font_size']:
                        font_size = fmt['font_size']
                    if not font_color and fmt['font_color']:
                        font_color = fmt['font_color']
                    if font_name and font_size:
                        break

            # Default values if not found
            if not font_name:
                font_name = 'Times New Roman'  # Default for headers
            if not font_size:
                font_size = Pt(10)  # Default header size

            # Clear all existing runs
            for run in list(paragraph.runs):
                run._element.getparent().remove(run._element)

            # Add new run with replaced text
            new_run = paragraph.add_run(new_text)

            # Apply formatting
            if preserve_formatting:
                new_run.font.name = font_name
                new_run.font.size = font_size

                # Apply style attributes (especially important for italic in individual template)
                if has_italic:
                    new_run.italic = True
                if has_bold:
                    new_run.bold = True
                if has_underline:
                    new_run.underline = True
                if font_color:
                    new_run.font.color.rgb = font_color

            return True

        return False

    def _process_paragraph(self, paragraph, data):
        """Process a single paragraph with placeholder replacement and selective bolding."""
        # List of placeholder keys whose values should be bolded
        bold_keys = [
            'Client Name', 'Client_Name',
            'Fiscal Year', 'Fiscal_Year', 'Tax Year', 'Tax_Year',
            'Fee', 'Fees', '$ Fees', 'Fee_Amount'
        ]

        original_text = paragraph.text

        if '{{FIRM_LOGO}}' in original_text:
            self._replace_logo_in_paragraph(paragraph, data)
            return

        placeholders_in_text = self.placeholder_pattern.findall(original_text)
        if not placeholders_in_text:
            return

        replacements_to_make = []
        text_has_changed = False

        for placeholder in placeholders_in_text:
            full_placeholder = f"{{{{{placeholder}}}}}"
            if full_placeholder not in original_text:
                continue  # Skip if this was a partial match inside another placeholder

            placeholder_key = placeholder.strip()
            replacement_value = self._get_replacement_value(placeholder_key, data)

            replacements_to_make.append({
                'placeholder': full_placeholder,
                'value': replacement_value,
                'bold': placeholder_key in bold_keys
            })
            text_has_changed = True

        if text_has_changed:
            self._update_paragraph_with_formatted_replacements(paragraph, replacements_to_make)

    # def _update_paragraph_runs(self, paragraph, new_text):
    #     """Updates a paragraph's runs while preserving formatting."""

    #     if paragraph.runs:
    #         first_run = paragraph.runs[0]
    #         font_name = first_run.font.name
    #         font_size = first_run.font.size
    #         is_bold = first_run.bold
    #         is_italic = first_run.italic

    #         paragraph.clear()

    #         if '\n' in new_text:
    #             lines = new_text.split('\n')
    #             for i, line in enumerate(lines):
    #                 if i > 0:
    #                     paragraph.add_run().add_break()
    #                 run = paragraph.add_run(line)
    #                 if font_name:
    #                     run.font.name = font_name
    #                 if font_size:
    #                     run.font.size = font_size
    #                 if any(word in line for word in ['Team', 'Associates', 'Accountants']):
    #                     run.bold = True
    #                 elif is_bold:
    #                     run.bold = is_bold
    #                 if is_italic:
    #                     run.italic = is_italic
    #         else:
    #             run = paragraph.add_run(new_text)
    #             if font_name:
    #                 run.font.name = font_name
    #             if font_size:
    #                     run.font.size = font_size
    #             if is_bold:
    #                 run.bold = is_bold
    #             if is_italic:
    #                 run.italic = is_italic
    #     else:
    #         paragraph.clear()
    #         run = paragraph.add_run(new_text)
    #         run.font.name = 'Microsoft Sans Serif'
    #         run.font.size = Pt(11)

    def _replace_logo_in_paragraph(self, paragraph, data):
        """Replace logo placeholder with actual logo"""
        paragraph.clear()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER  # Keep centered

        firm_type = data.get('Firm_Type', 'harshwal')
        logo_path = self.firms_config[firm_type]['logo_path']

        if logo_path and os.path.exists(logo_path):
            try:
                run = paragraph.add_run()
                run.add_picture(logo_path, width=Inches(2.5))
                logger.info(f"Logo inserted: {logo_path}")
                return True
            except Exception as e:
                logger.warning(f"Failed to insert logo {logo_path}: {e}")

        # Text fallback
        firm_name = self.firms_config[firm_type]['name']
        run = paragraph.add_run(f"{firm_name}")
        run.font.name = 'Times New Roman'  # Match document font
        run.font.size = Pt(16)
        run.bold = True

        paragraph.add_run().add_break()
        subtitle = paragraph.add_run("CERTIFIED PUBLIC ACCOUNTANTS")
        subtitle.font.name = 'Times New Roman'
        subtitle.font.size = Pt(11)
        subtitle.font.all_caps = True
        return False

    def _get_replacement_value(self, placeholder, data):
        """Get replacement value for placeholder"""
        if placeholder in data and data[placeholder] is not None:
            return str(data[placeholder])

        for key, value in data.items():
            if key.lower() == placeholder.lower() and value is not None:
                return str(value)

        logger.warning(f"No replacement found for: {placeholder}")
        return ''

    # Update the _add_firm_footer_to_all_sections method
    def _add_firm_footer_to_all_sections(self, doc, firm_config):
        """Add firm footer ONLY to the first page/section."""

        # Only add footer to the first section
        if doc.sections:
            first_section = doc.sections[0]

            # Set different_first_page_header_footer to True for all sections
            for section in doc.sections:
                section.different_first_page_header_footer = True

            # Add footer only to the first page footer of the first section
            first_page_footer = first_section.first_page_footer
            self._add_footer_content(first_page_footer, firm_config)  # Pass firm_config instead of text

            # Clear regular footers for all sections (pages after first)
            for section in doc.sections:
                # Clear regular footer (for pages after the first)
                for paragraph in list(section.footer.paragraphs):
                    p = paragraph._element
                    section.footer._element.remove(p)

            logger.info("Added footer only to the first page.")

    # Replace the existing _add_footer_content method with this updated version
    def _add_footer_content(self, footer, firm_config):
        """Helper function to clear and add content to a specific footer with clickable website link."""
        for paragraph in list(footer.paragraphs):
            p = paragraph._element
            footer._element.remove(p)

        footer_para = footer.add_paragraph()
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        self._add_top_border(footer_para)

        # Split footer into parts: address | website | phone
        address = firm_config['footer_address']
        website = firm_config['website']
        phone = firm_config['phone']

        # Add address part
        address_run = footer_para.add_run(f"{address} | ")
        address_run.font.name = 'Microsoft Sans Serif'
        address_run.font.size = Pt(9)

        # Add website as hyperlink using proper python-docx method
        self._add_hyperlink_to_paragraph(footer_para, website, f"https://{website}")

        # Add phone part
        phone_run = footer_para.add_run(f" | T {phone}")
        phone_run.font.name = 'Microsoft Sans Serif'
        phone_run.font.size = Pt(9)

    # Add this new method to the FinalDocumentProcessor class
    def _add_hyperlink_to_paragraph(self, paragraph, text, url):
        """Add a working hyperlink to a paragraph using proper python-docx methods."""
        try:
            # Create the hyperlink using python-docx relationship management
            part = paragraph.part
            r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                                  is_external=True)

            # Create hyperlink element
            hyperlink = OxmlElement('w:hyperlink')
            hyperlink.set(qn('r:id'), r_id)

            # Create run element
            run_element = OxmlElement('w:r')

            # Create run properties with hyperlink styling
            run_props = OxmlElement('w:rPr')

            # Font
            font_element = OxmlElement('w:rFonts')
            font_element.set(qn('w:ascii'), 'Microsoft Sans Serif')
            font_element.set(qn('w:hAnsi'), 'Microsoft Sans Serif')
            run_props.append(font_element)

            # Font size (9pt = 18 half-points)
            size_element = OxmlElement('w:sz')
            size_element.set(qn('w:val'), '18')
            run_props.append(size_element)

            # Blue color for hyperlink
            color_element = OxmlElement('w:color')
            color_element.set(qn('w:val'), '0563C1')  # Standard hyperlink blue
            run_props.append(color_element)

            # Underline
            underline_element = OxmlElement('w:u')
            underline_element.set(qn('w:val'), 'single')
            run_props.append(underline_element)

            run_element.append(run_props)

            # Add text
            text_element = OxmlElement('w:t')
            text_element.text = text
            run_element.append(text_element)

            hyperlink.append(run_element)
            paragraph._p.append(hyperlink)

            logger.info(f"Successfully created hyperlink for {url}")

        except Exception as e:
            logger.warning(f"Could not create hyperlink, falling back to regular text: {e}")
            # Fallback: add as regular text
            link_run = paragraph.add_run(text)
            link_run.font.name = 'Microsoft Sans Serif'
            link_run.font.size = Pt(9)
            link_run.font.color.rgb = RGBColor(5, 99, 193)  # Hyperlink blue
            link_run.font.underline = True

    def _add_top_border(self, paragraph):
        """Add top border to paragraph."""
        try:
            p = paragraph._p
            pPr = p.get_or_add_pPr()

            existing_borders = pPr.find(qn('w:pBdr'))
            if existing_borders is not None:
                pPr.remove(existing_borders)

            new_borders = OxmlElement('w:pBdr')
            pPr.append(new_borders)

            top = OxmlElement('w:top')
            top.set(qn('w:val'), 'single')
            top.set(qn('w:sz'), '6')
            top.set(qn('w:space'), '1')
            top.set(qn('w:color'), 'auto')
            new_borders.append(top)
        except Exception as e:
            logger.warning(f"Could not add top border: {e}")

    def _add_bottom_border(self, paragraph):
        """Add bottom border to paragraph."""
        try:
            p = paragraph._p
            pPr = p.get_or_add_pPr()

            pBdr = OxmlElement('w:pBdr')
            bottom_border = OxmlElement('w:bottom')
            bottom_border.set(qn('w:val'), 'single')
            bottom_border.set(qn('w:sz'), '12')  # Line thickness (1.5 pt)
            bottom_border.set(qn('w:space'), '1')
            bottom_border.set(qn('w:color'), 'auto')
            pBdr.append(bottom_border)
            pPr.append(pBdr)
        except Exception as e:
            logger.warning(f"Could not add bottom border to paragraph: {e}")

    def _add_page_number_field(self, paragraph):
        """Add a dynamic PAGE field to a paragraph."""
        run = paragraph.add_run()
        run.font.name = 'Microsoft Sans Serif'
        run.font.size = Pt(14)
        fldChar = OxmlElement('w:fldChar')
        fldChar.set(qn('w:fldCharType'), 'begin')
        run._r.append(fldChar)

        run = paragraph.add_run()
        run.font.name = 'Microsoft Sans Serif'
        run.font.size = Pt(14)
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = 'PAGE'
        run._r.append(instrText)

        run = paragraph.add_run()
        run.font.name = 'Microsoft Sans Serif'
        run.font.size = Pt(14)
        fldChar = OxmlElement('w:fldChar')
        fldChar.set(qn('w:fldCharType'), 'end')
        run._r.append(fldChar)


# Backward compatibility
DocumentProcessor = FinalDocumentProcessor


# Main processing function for external use
def process_client_document(template_path, client_data, firm_type, output_path):
    """Main function to process documents"""
    processor = FinalDocumentProcessor()
    processor.process_document(template_path, client_data, firm_type, output_path)
    return output_path