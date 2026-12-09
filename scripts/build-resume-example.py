"""Build the editable fictional resume from its visible HTML source.

Run with python-docx installed: python scripts/build-resume-example.py
The website article is the source of truth; this script does not fetch data.
"""
from html.parser import HTMLParser
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn


class ResumeReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.block = None
        self.text = []
        self.blocks = []
        self.contact = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'article' and attributes.get('id') == 'help-desk-resume':
            self.active = True
        if not self.active:
            return
        if tag in ('h3', 'h4', 'p', 'li'):
            if self.block:
                raise ValueError('Unexpected nested resume text block')
            self.block = tag
            self.text = []
            self.contact = 'resume-contact' in attributes.get('class', '').split()
        if tag == 'br' and self.block:
            self.text.append('\n')

    def handle_endtag(self, tag):
        if not self.active:
            return
        if tag == 'span' and self.contact:
            self.text.append('\n')
        if tag == self.block:
            value = '\n'.join(' '.join(line.split()) for line in ''.join(self.text).splitlines() if line.strip())
            if value:
                self.blocks.append((tag, value))
            self.block = None
            self.contact = False
        if tag == 'article':
            self.active = False

    def handle_data(self, text):
        if self.active and self.block:
            self.text.append(text)


def build(root):
    parser = ResumeReader()
    parser.feed((root / 'military-to-civilian-resume-examples/index.html').read_text(encoding='utf-8'))
    if len(parser.blocks) != 19 or parser.blocks[0] != ('h3', 'Jordan Example'):
        raise ValueError('Unexpected resume structure; review the HTML before rebuilding')
    document = Document()
    section = document.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = section.bottom_margin = Inches(1)
    section.left_margin = section.right_margin = Inches(1)
    section.header_distance = section.footer_distance = Inches(0.4)
    for name in ('Normal', 'Title', 'Heading 1', 'List Bullet', 'Footer'):
        style = document.styles[name]
        style.font.name = 'Times New Roman'
        style.font.size = Pt(12)
        style.font.color.rgb = RGBColor(0, 0, 0)
        properties = style.element.get_or_add_rPr()
        fonts = properties.get_or_add_rFonts()
        for attribute in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
            fonts.attrib.pop(qn('w:' + attribute), None)
        for attribute in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
            fonts.set(qn('w:' + attribute), 'Times New Roman')
        style.paragraph_format.line_spacing = 1.1
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.space_after = Pt(6)
    document.styles['Title'].font.size = Pt(18)
    document.styles['Title'].paragraph_format.keep_with_next = True
    for border in document.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'), 'nil')
    heading = document.styles['Heading 1']
    heading.font.size = Pt(15)
    heading.font.bold = True
    heading.paragraph_format.space_before = Pt(12)
    heading.paragraph_format.keep_with_next = True
    document.styles['List Bullet'].paragraph_format.space_after = Pt(3)
    note = document.add_paragraph('Fictional MOS2Career example for learning. Replace all details before applying.')
    note.paragraph_format.keep_with_next = True
    note.runs[0].font.size = Pt(10)
    note.runs[0].italic = True
    for tag, text in parser.blocks:
        style = {'h3': 'Title', 'h4': 'Heading 1', 'li': 'List Bullet'}.get(tag)
        paragraph = document.add_paragraph(text, style)
        paragraph.paragraph_format.widow_control = True
        if text.startswith('Information Technology Specialist (25B)'):
            paragraph.paragraph_format.keep_with_next = True
    footer = section.footer.paragraphs[0]
    footer.text = 'MOS2Career fictional resume example, reviewed December 8, 2026'
    footer.runs[0].font.size = Pt(9)
    document.core_properties.title = 'Army 25B to Civilian Help Desk Resume Example'
    document.core_properties.subject = 'Fictional editable military-to-civilian resume learning example'
    document.core_properties.author = 'MOS2Career'
    document.core_properties.last_modified_by = 'MOS2Career'
    document.core_properties.comments = 'Generated from the visible fictional HTML resume; no real candidate information.'
    output = root / 'assets/army-25b-civilian-resume-example.docx'
    document.save(output)
    print(f'Created {output} from {len(parser.blocks)} visible HTML blocks')


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1])
