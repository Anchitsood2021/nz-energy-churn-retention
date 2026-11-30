"""Render the versioned interview content as a readable, searchable PDF guide."""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer
from reportlab.platypus.tableofcontents import TableOfContents

from src.utils import ROOT


class StudyDoc(BaseDocTemplate):
    """Add real page-numbered contents entries after each section heading."""

    def afterFlowable(self, flowable: object) -> None:
        """Notify the two-pass table of contents of section pages."""
        if isinstance(flowable, Paragraph) and flowable.style.name == 'Section':
            title = flowable.getPlainText()
            key = 'section_' + str(self.seq.nextf('section'))
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, 0, False)
            self.notify('TOCEntry', (0, title, self.page, key))


def build_study_pdf() -> Path:
    """Rebuild the PDF from the same canonical content used by the Excel bank."""
    content = json.loads((ROOT / 'docs/interview_bank.json').read_text(encoding='utf-8'))
    target = ROOT / 'outputs/project3/Project_3_Interview_Guide.pdf'
    target.parent.mkdir(parents=True, exist_ok=True)
    fonts = Path(matplotlib.get_data_path()) / 'fonts/ttf'
    for name, filename in [('Study', 'DejaVuSans.ttf'), ('StudyBold', 'DejaVuSans-Bold.ttf'), ('StudyMono', 'DejaVuSansMono.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
    pdfmetrics.registerFontFamily('Study', normal='Study', bold='StudyBold', italic='Study', boldItalic='StudyBold')
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyStudy', fontName='Study', fontSize=9.2, leading=13.2, spaceAfter=6, textColor=colors.HexColor('#243347'), splitLongWords=True))
    styles.add(ParagraphStyle(name='Section', parent=styles['BodyStudy'], fontName='StudyBold', fontSize=19, leading=24, spaceBefore=8, spaceAfter=15, textColor=colors.HexColor('#183153')))
    styles.add(ParagraphStyle(name='Question', parent=styles['BodyStudy'], fontName='StudyBold', fontSize=11.2, leading=15, spaceBefore=10, spaceAfter=7, keepWithNext=True))
    styles.add(ParagraphStyle(name='CodeStudy', parent=styles['BodyStudy'], fontName='StudyMono', fontSize=8.1, leading=11.4, backColor=colors.HexColor('#F0F4F7'), borderPadding=7, spaceBefore=5, spaceAfter=10))
    styles.add(ParagraphStyle(name='TitleStudy', parent=styles['Section'], fontSize=28, leading=34, spaceAfter=20))
    styles.add(ParagraphStyle(name='SectionNoToc', parent=styles['Section']))
    styles.add(ParagraphStyle(name='ContentsStudy', parent=styles['BodyStudy'], fontSize=10, leading=16, leftIndent=0, firstLineIndent=0, alignment=TA_LEFT))

    def p(value: object, style: str = 'BodyStudy') -> Paragraph:
        text = str(value).replace('—', '-').replace('–', '-')
        return Paragraph(escape(text).replace('\n', '<br/>'), styles[style])

    def footer(canvas: object, doc: object) -> None:
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#D4DEE5'))
        canvas.line(18*mm, 18*mm, 192*mm, 18*mm)
        canvas.setFont('Study', 8)
        canvas.setFillColor(colors.HexColor('#536777'))
        canvas.drawString(18*mm, 12*mm, 'PROJECT 3  |  SYNTHETIC NZ ENERGY DATA  |  STUDY EDITION 30/11/2026')
        canvas.drawRightString(192*mm, 12*mm, str(doc.page))
        canvas.restoreState()

    document = StudyDoc(str(target), pagesize=(210*mm, 297*mm), leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=18*mm, bottomMargin=23*mm, title=content['title'], author='Anchit',
                        pageCompression=1, invariant=1)
    document.addPageTemplates(PageTemplate(id='StudyPage', frames=Frame(document.leftMargin, document.bottomMargin, document.width, document.height, id='body'), onPage=footer))
    story = [Spacer(1, 22*mm), p('NZ Energy Customer Churn & Retention Targeting', 'TitleStudy'),
             p('Project 3 | Interview study guide', 'SectionNoToc'), p(content['baseline']),
             p(f"{content['question_count']} original questions. 12 coding exercises. 6 cases. 3 truthful portfolio STAR outlines."),
             p('The same complete content appears in the accompanying Excel workbook. Questions are original practice prompts informed by published role requirements and hiring-process guidance, not claimed employer question leaks.'),
             p('Power BI checks marked USER-VERIFIED are pending your execution. Portfolio findings are not evidence of commercial impact.'), PageBreak(), p('Contents', 'SectionNoToc')]
    toc = TableOfContents()
    toc.levelStyles = [styles['ContentsStudy']]
    story.extend([toc, PageBreak()])
    sheets = content['sheets']
    story.append(p('How to use this guide', 'Section'))
    for label, value in sheets['How_To_Use'][1:]:
        story.extend([p(label, 'Question'), p(value)])
    questions = sheets['Questions']
    current_category = None
    for row in questions[1:]:
        if row[1] != current_category:
            current_category = row[1]
            story.extend([PageBreak(), p(current_category, 'Section')])
        card = [p(row[0] + '  ' + row[5], 'Question'), p(f'{row[2]} | {row[3]} | {row[4]}'), p(row[6])]
        for label, value in zip(questions[0][7:], row[7:]):
            card.append(p(f'{label}: {value}'))
        # Keep the trailing space with the card so it cannot spill onto an
        # otherwise empty page immediately before a section PageBreak.
        story.append(KeepTogether(card + [Spacer(1, 5*mm)]))
    for sheet_name, heading in [('Live_Coding', 'Live coding'), ('Case_Scenarios', 'Case scenarios'), ('STAR_Stories', 'STAR stories'), ('Sources', 'Sources')]:
        story.extend([PageBreak(), p(heading, 'Section')])
        matrix = sheets[sheet_name]
        for row in matrix[1:]:
            title = str(row[0]) + '  ' + str(row[1]) + (' | ' + str(row[2]) if sheet_name == 'Live_Coding' else '')
            card = [p(title, 'Question')]
            for label, value in zip(matrix[0][2:], row[2:]):
                if label == 'Solution':
                    card.extend([p('Solution:', 'Question'), p(value, 'CodeStudy')])
                else:
                    card.append(p(f'{label}: {value}'))
            story.append(KeepTogether(card + [Spacer(1, 4*mm)]))
    document.multiBuild(story)
    return target
