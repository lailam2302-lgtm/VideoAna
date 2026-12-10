import os
import docx
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml


def add_hyperlink(paragraph, url, text, color, underline):
    part = paragraph.part
    r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = docx.oxml.shared.OxmlElement('w:hyperlink')
    hyperlink.set(docx.oxml.shared.qn('r:id'), r_id)
    new_run = docx.oxml.shared.OxmlElement('w:r')
    rPr = docx.oxml.shared.OxmlElement('w:rPr')
    new_run.append(rPr)
    new_run.text = text
    hyperlink.append(new_run)

    r = paragraph.add_run()
    r._r.append(hyperlink)

    r.font.color.rgb = color
    r.font.underline = underline

    return hyperlink


def write_students_to_doc(students, filename):
    directory = os.path.dirname(filename)
    os.makedirs(directory, exist_ok=True)
    doc = Document()

    # Set page margins
    for section in doc.sections:
        section.top_margin = Cm(1.27)
        section.bottom_margin = Cm(1.27)
        section.left_margin = Cm(1.27)
        section.right_margin = Cm(1.27)

    # Set landscape orientation
    section = doc.sections[0]
    section.orientation = docx.enum.section.WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width

    headers = ['Student ID', 'Student Name', 'Concept', 'Target Text', 'Match', 'Marks(Full)', 'Time(mm:ss) & Link', 'Suggested Comments']
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.autofit = False  # Disable automatic fitting so custom widths apply

    # Column widths (giving ample width to Target Text to prevent wrapping)
    col_widths = [Cm(2.5), Cm(3.0), Cm(2.5), Cm(10.0), Cm(1.5), Cm(2.0), Cm(3.0), Cm(4.5)]

    # Set header columns
    hdr_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        hdr_cells[i].text = header
        hdr_cells[i].width = col_widths[i]
        hdr_cells[i].paragraphs[0].alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        hdr_cells[i].paragraphs[0].runs[0].font.size = Pt(11)
        shading_elm = parse_xml(r'<w:shd {} w:fill="D3D3D3"/>'.format(nsdecls('w')))
        hdr_cells[i]._tc.get_or_add_tcPr().append(shading_elm)

    # Set data rows
    for student in students:
        for target in student.targets:
            cells = table.add_row().cells

            # Set widths for each cell in row
            for idx, w in enumerate(col_widths):
                cells[idx].width = w

            cells[0].text = str(student.student_id)
            cells[1].text = str(student.student_name)
            cells[2].text = str(target.concept)
            
            # Prevent text wrapping on Target Text by setting no_wrap XML property
            cells[3].text = str(target.target_text)
            tcPr = cells[3]._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(r'<w:noWrap {}/>'.format(nsdecls('w'))))

            cells[4].text = str(target.match_result)
            
            if isinstance(target.full_score, (int, float)) and isinstance(target.match_result, (int, float)):
                marks_full = f"{target.calculate_score()} ({target.full_score})"
            else:
                marks_full = "X"
            cells[5].text = marks_full

            for cell in cells:
                cell.paragraphs[0].alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

            # Format timestamp display
            if isinstance(target.timestamp, str):
                cells[6].text = target.timestamp
            elif target.timestamp != -1:
                video_url = 'file://' + str(student.video_path) + '#t=' + str(target.timestamp)
                minutes, seconds = divmod(target.timestamp, 60)
                timestamp_str = f"{int(minutes):02d}:{int(seconds):02d}"
                p = cells[6].add_paragraph()
                add_hyperlink(p, video_url, timestamp_str, RGBColor(0x00, 0x00, 0xFF), True)
            else:
                cells[6].text = 'X'

            cells[7].text = str(target.comments)

    doc.save(filename)
