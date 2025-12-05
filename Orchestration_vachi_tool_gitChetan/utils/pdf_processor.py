# utils/pdf_processor.py - CORRECTED VERSION WITH PRECISE PLACEMENT

import fitz  # PyMuPDF
import re
import logging
from datetime import datetime
import os

class FixedPDFProcessor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_filename(self, client_name, draft_type, form_type, completion_date_str):
        clean_client = re.sub(r'[^\w\s-]', '', client_name).strip().replace(' ', '_')
        form_map = {'form_990': 'Form 990', 'form_199': 'Form 199', 'form_rrf1': 'RRF-1'}
        form_display = form_map.get(form_type, form_type)
        
        try:
            date_obj = datetime.strptime(completion_date_str, '%Y-%m-%d')
            date_str = date_obj.strftime('%m.%d.%Y')
        except (ValueError, TypeError):
            date_str = datetime.now().strftime('%m.%d.%Y')

        if draft_type == 'Prelim Draft': return f"{clean_client}_Prelim_draft_{date_str}_{form_display}.pdf"
        elif draft_type == 'Revised Draft': return f"{clean_client}_Revised_draft_{date_str}_{form_display}.pdf"
        elif draft_type == 'Final Package': return f"{clean_client}_Final_Tax_Return_{form_display}_{date_str}.pdf"
        else: return f"{clean_client}_{form_display}_{date_str}.pdf"
    
    def process_pdf(self, input_path, output_path, draft_type, client_name, form_type, completion_date_str, signature_path=None):
        try:
            doc = fitz.open(input_path)
            date_obj = datetime.strptime(completion_date_str, '%Y-%m-%d') if completion_date_str else datetime.now()
            
            if draft_type in ['Prelim Draft', 'Revised Draft']: self._add_header(doc, draft_type, date_obj)
            self._perform_redactions(doc, client_name)
            if draft_type == 'Final Package' and form_type in ['form_990', 'form_199'] and signature_path:
                self._insert_signature_precise_placement(doc, signature_path, date_obj, form_type)
            
            doc.save(output_path)
            doc.close()
            return True
        except Exception as e:
            self.logger.error(f"Error processing PDF {input_path}: {str(e)}", exc_info=True)
            return False
    
    def _add_header(self, doc, draft_type, date_obj):
        date_str = date_obj.strftime('%m.%d.%Y')
        header_text = f"{draft_type}_{date_str}"
        for page in doc:
            text_width = fitz.get_text_length(header_text, fontname="helv", fontsize=32)
            x_position = (page.rect.width - text_width) / 2
            page.insert_text((x_position, 30), header_text, fontsize=32, fontname="helv", color=(1, 0, 0))

    def _perform_redactions(self, doc, client_name):
        # Your redaction logic can be expanded here
        pass

    def _insert_signature_precise_placement(self, doc, signature_path, date_obj, form_type):
       
        """Insert signature on first page for Form 990 or Form 199"""
        if not os.path.exists(signature_path):
            self.logger.error(f"Signature file not found: {signature_path}")
            return
        
        try:
            first_page = doc[0]
            date_formatted = date_obj.strftime('%m/%d/%Y')
            self._insert_signature_improved(first_page, signature_path, date_formatted, form_type)
            
        except Exception as e:
            self.logger.error(f"Error inserting signature: {str(e)}")
    
    def _insert_signature_improved(self, page, signature_path, date_formatted, form_type):
        """Improved signature insertion with coordinate fallback - prevents duplicates"""
        try:
            signature_inserted = False
            date_inserted = False
            signature_position = None  # Track where signature was placed
            
            sig_width = 100
            sig_height = 12.5

            if form_type == 'form_990':
                clear_left_margin, clear_right_margin, clear_top_margin, clear_bottom_margin = 17.5, 14, 0, 0
            elif form_type == 'form_199':
                clear_left_margin, clear_right_margin, clear_top_margin, clear_bottom_margin = 0, 0, 0, 0
            else:
                clear_left_margin, clear_right_margin, clear_top_margin, clear_bottom_margin = 5, 10, 0, 1
            
            existing_name_patterns = ["SANWAR HARSHWAL, CPA", "SANWAR HARSHWAL", "Sanwar Harshwal, CPA", "Sanwar Harshwal"]
            
            all_name_areas = []
            for pattern in existing_name_patterns:
                all_name_areas.extend([(pattern, area) for area in page.search_for(pattern)])
            
            if all_name_areas:
                pattern_used, name_rect = all_name_areas[0]
                signature_rect = fitz.Rect(name_rect.x0, name_rect.y0 - 1, name_rect.x0 + sig_width, name_rect.y0 - 1 + sig_height)
                clear_name_rect = fitz.Rect(signature_rect.x0 - 1, signature_rect.y0 - 2, signature_rect.x1 + 22, signature_rect.y0 + 12)
                page.draw_rect(clear_name_rect, color=(1, 1, 1), fill=(1, 1, 1))
                page.insert_image(signature_rect, filename=signature_path)
                signature_inserted = True
                signature_position = signature_rect
                self.logger.info(f"Signature inserted by replacing '{pattern_used}'")
            
            if not signature_inserted:
                preparer_sig_patterns = ["Preparer's signature", "PREPARER'S SIGNATURE", "Preparer's"]
                for pattern in preparer_sig_patterns:
                    preparer_sig_areas = page.search_for(pattern)
                    if preparer_sig_areas:
                        sig_text_rect = preparer_sig_areas[0]
                        signature_rect = fitz.Rect(sig_text_rect.x0, sig_text_rect.y1 + 1, sig_text_rect.x0 + sig_width, sig_text_rect.y1 + 1 + sig_height)
                        clear_sig_rect = fitz.Rect(signature_rect.x0 - 1, signature_rect.y0 - 2, signature_rect.x1 + 22, signature_rect.y0 + 12)
                        page.draw_rect(clear_sig_rect, color=(1, 1, 1), fill=(1, 1, 1))
                        page.insert_image(signature_rect, filename=signature_path)
                        signature_inserted = True
                        signature_position = signature_rect
                        self.logger.info(f"Signature inserted below '{pattern}' text")
                        break
            
            if not signature_inserted:
                if form_type == 'form_990':
                    signature_x, signature_y = 3.00 * 72, 8.80 * 72
                elif form_type == 'form_199':
                    signature_x, signature_y = 2.10 * 72, 27.80 * 72
                else:
                    signature_x, signature_y = 1.0 * 72, 8.95 * 72
                
                signature_rect = fitz.Rect(signature_x, signature_y, signature_x + sig_width, signature_y + sig_height)
                clear_sig_rect = fitz.Rect(signature_rect.x0 - clear_left_margin, signature_rect.y0 - clear_top_margin, signature_rect.x1 + clear_right_margin, signature_rect.y1 + clear_bottom_margin)
                page.draw_rect(clear_sig_rect, color=(1, 1, 1), fill=(1, 1, 1))
                page.insert_image(signature_rect, filename=signature_path)
                signature_inserted = True
                signature_position = signature_rect
                self.logger.info("Signature inserted using coordinate fallback")
            
            # --- CHANGE: Date coordinates adjusted again based on feedback ---
            if form_type == 'form_990':
                # Shifted further left, Y-coordinate unified
                date_x = 5.04 * 72
                date_y = 9.55 * 72
            elif form_type == 'form_199':
                # Shifted further left
                date_x = 4.66 * 72
                date_y = 9.13 * 72
            else:
                date_x = 4.7 * 72
                date_y = 9.12 * 72

            # Clear a small area for the date text
            date_text_width = fitz.get_text_length(date_formatted, fontname="helv", fontsize=9)
            clear_date_rect = fitz.Rect(
                date_x - 2,
                date_y - 10, 
                date_x + date_text_width + 2,
                date_y + 2
            )
            page.draw_rect(clear_date_rect, color=(1, 1, 1), fill=(1, 1, 1))

            page.insert_text(
                (date_x, date_y),
                date_formatted,
                fontsize=9,
                fontname="helv",
                color=(0, 0, 0)
            )
            date_inserted = True
            self.logger.info(f"Date inserted using final adjusted coordinates for {form_type}")

            self.logger.info(f"Signature inserted: {signature_inserted}, Date inserted: {date_inserted}")
            
        except Exception as e:
            self.logger.error(f"Error in improved signature insertion: {str(e)}")