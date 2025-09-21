from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
from django.core.files.storage import default_storage
from bidi.algorithm import get_display
from arabic_reshaper import reshape
import os
from django.conf import settings

class LessonPDFGenerator:
    """Generate downloadable PDF lesson notes combining vocabulary and grammar"""

    def __init__(self):
        self.styles = getSampleStyleSheet()

        # Add Persian/RTL support
        try:
            # Try to register Persian fonts if available
            font_path = os.path.join(settings.STATIC_ROOT, 'fonts', 'IRANSans', 'IRANSansWeb.ttf')
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('IRANSans', font_path))
                self.persian_style = ParagraphStyle(
                    'Persian',
                    parent=self.styles['Normal'],
                    fontName='IRANSans',
                    fontSize=12,
                    leading=16,
                    alignment=2,  # Right alignment for Persian
                )
            else:
                self.persian_style = ParagraphStyle(
                    'Persian',
                    parent=self.styles['Normal'],
                    fontSize=12,
                    leading=16,
                    alignment=2,
                )
        except:
            self.persian_style = ParagraphStyle(
                'Persian',
                parent=self.styles['Normal'],
                fontSize=12,
                leading=16,
                alignment=2,
            )

        # Custom styles
        self.title_style = ParagraphStyle(
            'Title',
            parent=self.styles['Title'],
            fontSize=18,
            spaceAfter=20,
            alignment=1,  # Center alignment
        )

        self.heading_style = ParagraphStyle(
            'Heading',
            parent=self.styles['Heading1'],
            fontSize=14,
            spaceAfter=10,
        )

        self.vocab_style = ParagraphStyle(
            'Vocabulary',
            parent=self.styles['Normal'],
            fontSize=11,
            leftIndent=20,
        )

    def _prepare_persian_text(self, text):
        """Prepare Persian text for PDF rendering"""
        try:
            # Reshape Arabic text and apply bidirectional algorithm
            reshaped_text = reshape(text)
            bidi_text = get_display(reshaped_text)
            return bidi_text
        except:
            return text  # Return original text if processing fails

    def generate_lesson_pdf(self, lesson):
        """Generate PDF containing lesson vocabulary and grammar notes"""
        buffer = BytesIO()

        # Create PDF document
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )

        # Build document content
        content = []

        # Title page
        content.append(Paragraph(f"درس: {lesson.title}", self.title_style))
        content.append(Spacer(1, 1*cm))

        # Vocabulary section
        vocab_content = self._build_vocabulary_section(lesson)
        if vocab_content:
            content.append(Paragraph("واژگان درس", self.heading_style))
            content.extend(vocab_content)
            content.append(PageBreak())

        # Grammar section
        grammar_content = self._build_grammar_section(lesson)
        if grammar_content:
            content.append(Paragraph("گرامر درس", self.heading_style))
            content.extend(grammar_content)

        # Generate PDF
        doc.build(content)

        # Get PDF data
        pdf_data = buffer.getvalue()
        buffer.close()

        return pdf_data

    def _build_vocabulary_section(self, lesson):
        """Build vocabulary section of the PDF"""
        content = []

        vocabulary_items = []

        # Collect vocabulary from all parts in the lesson
        for part in lesson.parts.all():
            if part.type_part == 'Vocabulary':
                # Get vocabulary from trainings
                for training in part.trainings.all().order_by('order'):
                    vocab_data = training.content
                    if isinstance(vocab_data, dict):
                        vocabulary_items.append({
                            'word': self._prepare_persian_text(vocab_data.get('word', '')),
                            'meaning': self._prepare_persian_text(vocab_data.get('meaning', '')),
                            'pronunciation': vocab_data.get('pronunciation', ''),
                        })
            elif part.type_part == 'Vocabulary Exercise':
                # Extract display words
                for training in part.trainings.all().order_by('order'):
                    vocab_data = training.content
                    if isinstance(vocab_data, dict):
                        vocabulary_items.append({
                            'word': self._prepare_persian_text(vocab_data.get('word', '')),
                            'meaning': self._prepare_persian_text('کلمه از تمرین واژگان'),
                            'pronunciation': '',
                        })

        if vocabulary_items:
            # Create vocabulary table
            table_data = [['کلمه', 'معنی فارسی', 'تلفظ']]
            table_data.extend([
                [item['word'], item['meaning'], item['pronunciation']]
                for item in vocabulary_items
            ])

            vocab_table = Table(table_data, colWidths=[4*cm, 8*cm, 4*cm])
            vocab_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
            ]))

            content.append(vocab_table)
            content.append(Spacer(1, 0.5*cm))

        return content

    def _build_grammar_section(self, lesson):
        """Build grammar section of the PDF"""
        content = []

        grammar_explanations = []

        # Collect grammar from all parts in the lesson
        for part in lesson.parts.all():
            if part.type_part == 'Grammar':
                # Get grammar explanations from trainings
                for training in part.trainings.all().order_by('order'):
                    grammar_data = training.content
                    if isinstance(grammar_data, dict):
                        title = grammar_data.get('concept', 'مفهوم گرامری')
                        explanation = grammar_data.get('explanation', '')
                        examples = grammar_data.get('examples', [])

                        # Add grammar concept
                        content.append(Paragraph(self._prepare_persian_text(title), self.heading_style))

                        if explanation:
                            content.append(Paragraph(self._prepare_persian_text(explanation), self.persian_style))

                        if examples:
                            content.append(Paragraph("مثال‌ها:", self.persian_style))
                            for example in examples:
                                content.append(Paragraph(f"• {self._prepare_persian_text(example)}", self.vocab_style))

                        content.append(Spacer(1, 0.3*cm))

        return content

def generate_lesson_pdf(lesson):
    """Convenience function for generating lesson PDF"""
    generator = LessonPDFGenerator()
    return generator.generate_lesson_pdf(lesson)
