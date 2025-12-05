import os
import logging
from docx import Document
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class TemplateProcessor:
    """Processes Word templates with placeholders like {{Client Name}}"""

    def __init__(self):
        self.placeholder_pattern = re.compile(r'\{\{([^}]+)\}\}')
        # Updated field mapping to match actual template placeholders
        self.field_mapping = {
            # Form field -> Template placeholder variations
            'Client_Name': ['Client Name', 'Client_Name'],
            'Client Name': ['Client Name', 'Client_Name'],
            'Date': ['Date'],
            'Address': ['Address', 'Street Address'],
            'Street_Address': ['Street Address'],
            'City': ['City'],
            'State': ['State'],
            'ZIP_Code': ['ZIP Code'],
            'Tax_Year': ['Tax Year'],
            'Fiscal_Year': ['Fiscal Year'],
            'Fee': ['Fee', 'Fees', '$ Fees', 'Fee_Amount'],
            'Fee_Amount': ['Fee', 'Fees', '$ Fees'],
            'Service_1': ['Service 1', 'Service_1'],
            'Service_2': ['Service 2', 'Service_2'],
            'Service': ['Service'],
        }

        # Placeholders that should NOT be processed by template processor
        # These will be handled by firm branding
        self.firm_placeholders = [
            'FIRM_LOGO',
            'FIRM_ADDRESS',
            'CLOSING Statement',
            'Closing Statement',
            'CLOSING STATEMENT'
        ]

    def process_template(self, template_path, client_data, output_path):
        """Process a Word template by replacing placeholders with client data"""
        try:
            if not os.path.exists(template_path):
                raise FileNotFoundError(f"Template file not found: {template_path}")

            doc = Document(template_path)

            # Prepare enhanced client data
            enhanced_data = self._prepare_client_data(client_data)

            logger.debug(f"Processing template with data: {enhanced_data}")

            # Process all paragraphs in the document body
            for paragraph in doc.paragraphs:
                self._replace_placeholders_in_paragraph(paragraph, enhanced_data)

            # Process all tables in the document body
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            self._replace_placeholders_in_paragraph(paragraph, enhanced_data)

            # Process headers and footers for each section
            for section_idx, section in enumerate(doc.sections):
                # Process header
                self._process_header(section.header, enhanced_data, section_idx)

                # Process footer
                for paragraph in section.footer.paragraphs:
                    self._replace_placeholders_in_paragraph(paragraph, enhanced_data)

                for table in section.footer.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            for paragraph in cell.paragraphs:
                                self._replace_placeholders_in_paragraph(paragraph, enhanced_data)

            # Save the processed document
            doc.save(output_path)
            logger.info(f"Successfully processed template: {output_path}")

        except Exception as e:
            logger.error(f"Error processing template: {str(e)}")
            raise

    def _process_header(self, header, client_data, section_idx):
        """Process header section with special handling for client names"""

        # Get client name for header
        client_name = client_data.get('Client Name') or client_data.get('Client_Name', 'Unknown Client')

        # Process existing header paragraphs first
        for paragraph in header.paragraphs:
            self._replace_placeholders_in_paragraph(paragraph, client_data)

        # Process header tables
        for table in header.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_placeholders_in_paragraph(paragraph, client_data)

        # For pages after the first, add client name header if not already present
        if section_idx > 0:
            self._add_client_name_to_header(header, client_name)

    def _add_client_name_to_header(self, header, client_name):
        """Add client name to header for continuation pages"""
        try:
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.enum.table import WD_ALIGN_VERTICAL
            from docx.oxml import OxmlElement
            from docx.oxml.shared import qn

            # Clear existing header content
            for paragraph in header.paragraphs:
                paragraph.clear()

            # Create a table for header layout (client name + page number)
            if header.tables:
                # Use existing table
                table = header.tables[0]
            else:
                # Create new table
                table = header.add_table(rows=1, cols=2)
                table.autofit = False

            # Set column widths
            table.columns[0].width = Inches(5.0)  # Client name column
            table.columns[1].width = Inches(1.5)  # Page number column

            # Left cell: Client Name with underline
            left_cell = table.cell(0, 0)
            left_cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM

            # Clear cell and add client name
            left_cell.paragraphs[0].clear()
            client_para = left_cell.paragraphs[0]
            client_run = client_para.add_run(client_name)
            client_run.font.name = 'Microsoft Sans Serif'
            client_run.font.size = Pt(14)
            client_run.bold = True
            client_run.italic = True

            # Add bottom border to create underline effect
            self._add_paragraph_bottom_border(client_para)

            # Right cell: Page number
            right_cell = table.cell(0, 1)
            right_cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM

            # Clear cell and add page number
            right_cell.paragraphs[0].clear()
            page_para = right_cell.paragraphs[0]
            page_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT

            # Add "Page " text
            page_text_run = page_para.add_run("Page ")
            page_text_run.font.name = 'Microsoft Sans Serif'
            page_text_run.font.size = Pt(11)

            # Add dynamic page number field
            self._add_page_number_field(page_para)

            # Add bottom border to page number cell too
            self._add_paragraph_bottom_border(page_para)

            logger.info(f"Added client name '{client_name}' to header")

        except Exception as e:
            logger.error(f"Error adding client name to header: {str(e)}")

    def _add_paragraph_bottom_border(self, paragraph):
        """Add bottom border to paragraph"""
        try:
            from docx.oxml import OxmlElement
            from docx.oxml.shared import qn

            p = paragraph._p
            pPr = p.get_or_add_pPr()

            # Add bottom border
            pBdr = OxmlElement('w:pBdr')
            bottom_border = OxmlElement('w:bottom')
            bottom_border.set(qn('w:val'), 'single')
            bottom_border.set(qn('w:sz'), '12')  # Line thickness
            bottom_border.set(qn('w:space'), '0')
            bottom_border.set(qn('w:color'), 'auto')
            pBdr.append(bottom_border)
            pPr.append(pBdr)

        except Exception as e:
            logger.warning(f"Could not add bottom border: {str(e)}")

    def _add_page_number_field(self, paragraph):
        """Add page number field to paragraph"""
        try:
            from docx.oxml import OxmlElement
            from docx.oxml.shared import qn

            # Create field element for page number
            fld_simple = OxmlElement('w:fldSimple')
            fld_simple.set(qn('w:instr'), 'PAGE')

            # Create run for the field
            run_element = OxmlElement('w:r')
            run_props = OxmlElement('w:rPr')

            # Add font properties
            font_element = OxmlElement('w:rFonts')
            font_element.set(qn('w:ascii'), 'Microsoft Sans Serif')
            font_element.set(qn('w:hAnsi'), 'Microsoft Sans Serif')
            run_props.append(font_element)

            # Add font size (11pt = 22 half-points)
            size_element = OxmlElement('w:sz')
            size_element.set(qn('w:val'), '22')
            run_props.append(size_element)

            run_element.append(run_props)

            # Add text element with placeholder
            text_element = OxmlElement('w:t')
            text_element.text = '2'  # Placeholder for page number
            run_element.append(text_element)

            fld_simple.append(run_element)
            paragraph._p.append(fld_simple)

        except Exception as e:
            logger.warning(f"Could not add page number field: {str(e)}")
            # Fallback to static page number
            run = paragraph.add_run("2")
            run.font.name = 'Microsoft Sans Serif'
            run.font.size = Pt(11)

    def _prepare_client_data(self, client_data):
        """Prepare and enhance client data with defaults and address parsing"""
        enhanced_data = dict(client_data)

        # Set default date if not provided
        if not enhanced_data.get('Date'):
            enhanced_data['Date'] = datetime.now().strftime('%B %d, %Y')
        else:
            # Convert date format if it's in YYYY-MM-DD format
            date_str = enhanced_data.get('Date')
            if date_str and '-' in date_str:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    enhanced_data['Date'] = date_obj.strftime('%B %d, %Y')
                except:
                    pass

        # CRITICAL FIX: Handle address parsing for individual template
        address = enhanced_data.get('Address', '')
        if address:
            logger.debug(f"Original address: {address}")

            # Parse the full address into components
            address_parts = [part.strip() for part in address.split(',')]

            if len(address_parts) >= 1:
                enhanced_data['Street Address'] = address_parts[0]
                logger.debug(f"Street Address: {address_parts[0]}")

            if len(address_parts) >= 2:
                enhanced_data['City'] = address_parts[1]
                logger.debug(f"City: {address_parts[1]}")

            if len(address_parts) >= 3:
                # Third part contains state and ZIP
                state_zip = address_parts[2].strip()
                state_zip_parts = state_zip.split()

                if len(state_zip_parts) >= 2:
                    enhanced_data['State'] = ' '.join(state_zip_parts[:-1])
                    enhanced_data['ZIP Code'] = state_zip_parts[-1]
                    logger.debug(f"State: {enhanced_data['State']}, ZIP: {enhanced_data['ZIP Code']}")
                else:
                    enhanced_data['State'] = state_zip
                    enhanced_data['ZIP Code'] = ''

        # Handle individual components if provided directly
        if not address:
            components = []
            if enhanced_data.get('Street_Address'):
                components.append(enhanced_data['Street_Address'])
                enhanced_data['Street Address'] = enhanced_data['Street_Address']
            if enhanced_data.get('City'):
                components.append(enhanced_data['City'])

            state_zip = []
            if enhanced_data.get('State'):
                state_zip.append(enhanced_data['State'])
            if enhanced_data.get('ZIP_Code'):
                state_zip.append(enhanced_data['ZIP_Code'])
                enhanced_data['ZIP Code'] = enhanced_data['ZIP_Code']

            if state_zip:
                components.append(' '.join(state_zip))

            if components:
                enhanced_data['Address'] = ', '.join(components)

        # Format fee properly - CRITICAL FIX for $ Fees placeholder
        fee_value = enhanced_data.get('Fee') or enhanced_data.get('Fee_Amount', '')
        if fee_value:
            try:
                clean_fee = str(fee_value).replace('$', '').replace(',', '').strip()
                if clean_fee:
                    fee_amount = float(clean_fee)
                    # Set all possible fee placeholder variations
                    enhanced_data['Fee'] = f"${fee_amount:,.0f}"
                    enhanced_data['Fees'] = f"${fee_amount:,.0f}"
                    enhanced_data['$ Fees'] = f"${fee_amount:,.0f}"
                    enhanced_data['Fee_Amount'] = f"${fee_amount:,.0f}"
            except:
                enhanced_data['Fee'] = str(fee_value)
                enhanced_data['Fees'] = str(fee_value)
                enhanced_data['$ Fees'] = str(fee_value)

        # Handle services for exempt organization
        if enhanced_data.get('Service_1'):
            enhanced_data['Service 1'] = enhanced_data['Service_1']
        if enhanced_data.get('Service_2'):
            enhanced_data['Service 2'] = enhanced_data['Service_2']

        logger.debug(f"Final enhanced data: {enhanced_data}")
        return enhanced_data

    def _replace_placeholders_in_paragraph(self, paragraph, client_data):
        """Replace placeholders in a single paragraph"""
        original_text = paragraph.text

        # Find all placeholders in the text
        placeholders = self.placeholder_pattern.findall(original_text)

        if not placeholders:
            return

        # Build replacement text
        new_text = original_text
        replacements_made = []

        for placeholder in placeholders:
            # Skip firm-specific placeholders
            if placeholder.strip() in self.firm_placeholders:
                logger.debug(f"Skipping firm placeholder: {placeholder}")
                continue

            placeholder_full = f"{{{{{placeholder}}}}}"
            replacement_value = self._get_replacement_value(placeholder, client_data)

            if replacement_value:
                new_text = new_text.replace(placeholder_full, replacement_value)
                replacements_made.append(f"{placeholder} -> '{replacement_value}'")
                logger.debug(f"Replaced {placeholder} with '{replacement_value}'")
            else:
                # For missing values, replace with empty string
                new_text = new_text.replace(placeholder_full, '')
                logger.warning(f"No replacement found for placeholder: {placeholder}")

        # Only update if there were changes
        if new_text != original_text:
            # Clear the paragraph and add new text
            paragraph.clear()
            run = paragraph.add_run(new_text)
            run.font.name = 'Microsoft Sans Serif'
            run.font.size = self._get_font_size(11)

            if replacements_made:
                logger.debug(f"Applied replacements: {', '.join(replacements_made)}")

    def _get_replacement_value(self, placeholder, client_data):
        """Get the replacement value for a placeholder with intelligent matching"""
        placeholder = placeholder.strip()

        # Skip firm placeholders
        if placeholder in self.firm_placeholders:
            return None

        # Direct match first
        if placeholder in client_data:
            value = client_data[placeholder]
            return str(value) if value is not None else ''

        # Try mapped matches
        for form_field, template_fields in self.field_mapping.items():
            if placeholder in template_fields:
                value = client_data.get(form_field)
                if value is not None:
                    return str(value)

        # Try case-insensitive matching
        placeholder_lower = placeholder.lower()
        for key, value in client_data.items():
            if key.lower() == placeholder_lower:
                return str(value) if value is not None else ''

        # Try partial matching for common variations
        for key, value in client_data.items():
            key_lower = key.lower()
            if ('name' in placeholder_lower and 'name' in key_lower) or \
               ('address' in placeholder_lower and 'address' in key_lower) or \
               ('fee' in placeholder_lower and 'fee' in key_lower) or \
               ('year' in placeholder_lower and 'year' in key_lower) or \
               ('service' in placeholder_lower and 'service' in key_lower):
                if value is not None:
                    return str(value)

        return ''

    def _get_font_size(self, size):
        """Get font size object"""
        try:
            from docx.shared import Pt
            return Pt(size)
        except:
            return None

    def extract_placeholders_from_template(self, template_path):
        """Extract all placeholders from a template file"""
        try:
            if not os.path.exists(template_path):
                return []

            doc = Document(template_path)
            placeholders = set()

            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                found = self.placeholder_pattern.findall(paragraph.text)
                placeholders.update(found)

            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            found = self.placeholder_pattern.findall(paragraph.text)
                            placeholders.update(found)

            # Extract from headers and footers
            for section in doc.sections:
                for paragraph in section.header.paragraphs:
                    found = self.placeholder_pattern.findall(paragraph.text)
                    placeholders.update(found)

                for paragraph in section.footer.paragraphs:
                    found = self.placeholder_pattern.findall(paragraph.text)
                    placeholders.update(found)

            return sorted(list(placeholders))

        except Exception as e:
            logger.error(f"Error extracting placeholders from template: {str(e)}")
            return []