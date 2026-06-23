import io
import json
import logging
import re
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, JSONResponse
from sqlalchemy.orm import Session
from database.config import get_db
from database.models import User, Video, VideoChunk, Report
from api.video import get_current_user_from_token

# ReportLab Imports
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# Python-docx Imports
# pyrefly: ignore [missing-import]
from docx import Document
# pyrefly: ignore [missing-import]
from docx.shared import Inches, Pt, RGBColor
# pyrefly: ignore [missing-import]
from docx.enum.text import WD_ALIGN_PARAGRAPH

import os
import html
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)

# Register fonts on module load
REPORTS_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(REPORTS_DIR)
FONT_DIR = os.path.join(BACKEND_DIR, "resources", "fonts")

def ensure_fonts_downloaded():
    import httpx
    fonts_to_download = {
        "DejaVuSans.ttf": "https://github.com/senotrusov/dejavu-fonts-ttf/raw/master/ttf/DejaVuSans.ttf",
        "DejaVuSans-Bold.ttf": "https://github.com/senotrusov/dejavu-fonts-ttf/raw/master/ttf/DejaVuSans-Bold.ttf",
        "NotoSansDevanagari-Regular.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf",
        "NotoSansDevanagari-Bold.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"
    }
    
    os.makedirs(FONT_DIR, exist_ok=True)
    
    for name, url in fonts_to_download.items():
        path = os.path.join(FONT_DIR, name)
        if not os.path.exists(path):
            try:
                logger.info(f"Downloading font {name} from {url}...")
                r = httpx.get(url, timeout=30.0, follow_redirects=True)
                if r.status_code == 200:
                    with open(path, "wb") as f:
                        f.write(r.content)
                    logger.info(f"Successfully downloaded font {name}")
                else:
                    logger.error(f"Failed to download font {name}: status code {r.status_code}")
            except Exception as e:
                logger.error(f"Error downloading font {name}: {e}", exc_info=True)

def register_fonts():
    try:
        ensure_fonts_downloaded()
        
        reg_path = os.path.join(FONT_DIR, "DejaVuSans.ttf")
        bold_path = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
        dev_reg_path = os.path.join(FONT_DIR, "NotoSansDevanagari-Regular.ttf")
        dev_bold_path = os.path.join(FONT_DIR, "NotoSansDevanagari-Bold.ttf")
        
        if all(os.path.exists(p) for p in [reg_path, bold_path, dev_reg_path, dev_bold_path]):
            pdfmetrics.registerFont(TTFont("DejaVuSans", reg_path))
            pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", bold_path))
            pdfmetrics.registerFont(TTFont("NotoSansDevanagari", dev_reg_path))
            pdfmetrics.registerFont(TTFont("NotoSansDevanagari-Bold", dev_bold_path))
            logger.info("Successfully registered DejaVuSans and NotoSansDevanagari fonts in reports.py")
        else:
            logger.warning("Font files missing in resources/fonts. PDF reports may fail rendering non-ASCII text.")
    except Exception as e:
        logger.error(f"Error registering fonts: {e}", exc_info=True)

register_fonts()

def format_multilingual_text(text: str, is_bold: bool = False) -> str:
    """
    Format string with HTML-like font markup tags for ReportLab Paragraph.
    Characters supported by DejaVuSans (English/Latin/Arabic/etc.) are left as-is (escaped).
    Characters supported by NotoSansDevanagari (Hindi) are wrapped in <font face="..."> tags.
    Unsupported characters (like emojis) are skipped to prevent tofu boxes.
    """
    if not text:
        return ""
        
    latin_font_name = "DejaVuSans-Bold" if is_bold else "DejaVuSans"
    hindi_font_name = "NotoSansDevanagari-Bold" if is_bold else "NotoSansDevanagari"
    
    try:
        font_latin = pdfmetrics.getFont(latin_font_name)
        font_hindi = pdfmetrics.getFont(hindi_font_name)
    except Exception:
        return html.escape(text)

    sanitized_chunks = []
    for char in text:
        if char in ('\n', '\r', '\t', ' '):
            sanitized_chunks.append(char)
            continue
            
        char_code = ord(char)
        has_latin = hasattr(font_latin, 'face') and hasattr(font_latin.face, 'charToGlyph') and char_code in font_latin.face.charToGlyph
        has_hindi = hasattr(font_hindi, 'face') and hasattr(font_hindi.face, 'charToGlyph') and char_code in font_hindi.face.charToGlyph
        
        if has_latin:
            sanitized_chunks.append(html.escape(char))
        elif has_hindi:
            sanitized_chunks.append(f'<font face="{hindi_font_name}">{html.escape(char)}</font>')
        else:
            continue
            
    return "".join(sanitized_chunks)

from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        # Cover page (Page 1) doesn't get headers/footers/page numbers
        if self._pageNumber == 1:
            return

        self.saveState()
        self.setFont("DejaVuSans", 8)
        self.setFillColor('#666666')
        
        # Draw running header (top)
        self.drawString(54, letter[1] - 35, "Video Intelligence Report")
        
        # Draw top divider line
        self.setStrokeColor('#E0E0E0')
        self.setLineWidth(0.5)
        self.line(54, letter[1] - 40, letter[0] - 54, letter[1] - 40)
        
        # Draw running footer (bottom)
        self.drawString(54, 30, "VideoMind AI Intelligence Platform")
        
        # Draw page numbers bottom-center
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawCentredString(letter[0] / 2.0, 30, page_text)
        
        self.restoreState()


router = APIRouter(prefix="/api/reports", tags=["reports"])

def get_clean_filename(title: str, channel: str) -> str:
    title_part = title or "Video"
    channel_part = channel or "Channel"
    combined = f"{title_part}_{channel_part}_Report"
    cleaned = re.sub(r'[<>:"/\\|?*,\x00-\x1f;]', '', combined)
    cleaned = re.sub(r'[\s-]+', '_', cleaned)
    cleaned = cleaned.strip('_')
    return cleaned[:100]

@router.get("/pdf/{video_id}")
async def export_pdf(
    video_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print("PDF export requested", flush=True)
    logger.info("PDF export requested")
    
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "Video not found"}
        )
        
    print("Video loaded", flush=True)
    logger.info("Video loaded")

    from api.video import self_heal_video_if_needed
    await self_heal_video_if_needed(video, db)

    # Helper for safe logging (ASCII fallback if console encoding fails)
    def safe_log(msg: str):
        try:
            print(msg, flush=True)
        except UnicodeEncodeError:
            print(msg.encode('ascii', errors='replace').decode('ascii'), flush=True)

    safe_log(f"[EXPORT] Video ID: {video.id}")
    safe_log(f"[EXPORT] Transcript length: {len(video.transcript) if video.transcript else 0}")
    safe_log(f"[EXPORT] Summary length: {len(video.summary) if video.summary else 0}")
    safe_log(f"[EXPORT] First 500 transcript characters: {repr(video.transcript[:500]) if video.transcript else 'None'}")
    safe_log(f"[EXPORT] First 500 summary characters: {repr(video.summary[:500]) if video.summary else 'None'}")
    safe_log(f"[EXPORT] Data passed to PDF generator - Transcript type: {type(video.transcript)}")
    
    if video.transcript:
        safe_log(f"[EXPORT] type(data): {type(video.transcript)}")
        safe_log(f"[EXPORT] encoding: UTF-8 (Python 3 native str)")
        safe_log(f"[EXPORT] repr(first_200_characters): {repr(video.transcript[:200])}")

    has_valid_summary = False
    if video.summary:
        try:
            s_data = json.loads(video.summary)
            if isinstance(s_data, dict) and s_data.get("quick") and s_data.get("detailed") and s_data.get("executive"):
                has_valid_summary = True
        except Exception:
            pass

    if not has_valid_summary:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Summary not generated"}
        )
        
    try:
        print("PDF generation started", flush=True)
        logger.info("PDF generation started")
        
        chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).count()
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=54
        )
        
        styles = getSampleStyleSheet()
        
        # Styles definition
        title_style = ParagraphStyle(
            'CoverTitle',
            parent=styles['Normal'],
            fontName='DejaVuSans-Bold',
            fontSize=24,
            leading=30,
            alignment=TA_CENTER,
            textColor='#1A1A1A',
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            'CoverSubtitle',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=13,
            leading=17,
            alignment=TA_CENTER,
            textColor='#666666',
            spaceAfter=40
        )
        
        meta_style = ParagraphStyle(
            'CoverMeta',
            parent=styles['Normal'],
            fontName='DejaVuSans-Bold',
            fontSize=11,
            leading=16,
            textColor='#333333',
            spaceAfter=8
        )
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='DejaVuSans-Bold',
            fontSize=16,
            leading=20,
            textColor='#D92323',
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )
        
        subheading_style = ParagraphStyle(
            'SectionSubheading',
            parent=styles['Normal'],
            fontName='DejaVuSans-Bold',
            fontSize=12,
            leading=16,
            textColor='#1A1A1A',
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True
        )
        
        body_style = ParagraphStyle(
            'BodyTextCustom',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=10,
            leading=14,
            textColor='#333333',
            spaceAfter=10
        )
        
        bullet_style = ParagraphStyle(
            'BulletCustom',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=10,
            leading=14,
            textColor='#333333',
            leftIndent=15,
            firstLineIndent=-10,
            spaceAfter=6
        )
        
        story = []
        
        # COVER PAGE
        story.append(Spacer(1, 100))
        story.append(Paragraph("Video Intelligence Report", title_style))
        story.append(Paragraph("Analysis generated by VideoMind AI", subtitle_style))
        story.append(Spacer(1, 80))
        
        fmt_title = format_multilingual_text(video.title or 'Untitled Video', is_bold=True)
        fmt_channel = format_multilingual_text(video.channel_name or 'Unknown Channel', is_bold=True)
        fmt_status = format_multilingual_text(video.status or '', is_bold=True)
        story.append(Paragraph(f"<b>Title:</b> {fmt_title}", meta_style))
        story.append(Paragraph(f"<b>Channel:</b> {fmt_channel}", meta_style))
        story.append(Paragraph(f"<b>Processed:</b> {video.created_at.strftime('%Y-%m-%d') if video.created_at else ''}", meta_style))
        story.append(Paragraph(f"<b>Status:</b> {fmt_status}", meta_style))
        
        story.append(PageBreak())
        
        # Parse Summary JSON
        try:
            summary_data = json.loads(video.summary)
        except Exception:
            summary_data = {}
            
        # EXECUTIVE SUMMARY
        story.append(Paragraph("<u>Executive Summary</u>", heading_style))
        exec_text = summary_data.get("executive", "")
        if exec_text:
            exec_text = exec_text.replace('\r\n', '\n')
            paragraphs = exec_text.split('\n')
            for p_text in paragraphs:
                p_text = p_text.strip()
                if p_text:
                    fmt_p_text = format_multilingual_text(p_text, is_bold=False)
                    story.append(Paragraph(fmt_p_text, body_style))
        else:
            story.append(Paragraph("No executive summary generated.", body_style))
            
        story.append(Spacer(1, 15))
        
        # QUICK SUMMARY
        story.append(Paragraph("<u>Quick Summary</u>", heading_style))
        quick_bullets = summary_data.get("quick", [])
        if quick_bullets:
            for bullet in quick_bullets:
                fmt_bullet = format_multilingual_text(bullet, is_bold=False)
                story.append(Paragraph(f"&bull; {fmt_bullet}", bullet_style))
        else:
            story.append(Paragraph("No quick summary highlights generated.", body_style))
            
        story.append(Spacer(1, 15))
        
        # DETAILED SUMMARY
        story.append(Paragraph("<u>Detailed Summary</u>", heading_style))
        detailed_sections = summary_data.get("detailed", [])
        if detailed_sections:
            for section in detailed_sections:
                sec_title = section.get("title", "Overview")
                sec_desc = section.get("desc") or section.get("description") or ""
                fmt_sec_title = format_multilingual_text(sec_title, is_bold=True)
                fmt_sec_desc = format_multilingual_text(sec_desc, is_bold=False)
                story.append(Paragraph(fmt_sec_title, subheading_style))
                story.append(Paragraph(fmt_sec_desc, body_style))
                story.append(Spacer(1, 5))
        else:
            story.append(Paragraph("No detailed summary sections generated.", body_style))
            
        story.append(Spacer(1, 15))

        # KEY INSIGHTS
        story.append(Paragraph("<u>Key Insights</u>", heading_style))
        key_insights = summary_data.get("key_insights", [])
        if key_insights:
            for insight in key_insights:
                fmt_insight = format_multilingual_text(insight, is_bold=False)
                story.append(Paragraph(f"&bull; {fmt_insight}", bullet_style))
        else:
            story.append(Paragraph("No key insights generated.", body_style))

        story.append(PageBreak())
        
        # TRANSCRIPT APPENDIX
        story.append(Paragraph("<u>Transcript Appendix</u>", heading_style))
        transcript_text = video.transcript or "No transcript available."
        
        # Limit if extremely large (e.g. 15,000 characters)
        char_limit = 15000
        if len(transcript_text) > char_limit:
            transcript_text = transcript_text[:char_limit] + "\n\n... [Transcript truncated for report length] ..."
            
        paragraphs = transcript_text.split("\n")
        for p_text in paragraphs:
            p_text = p_text.strip()
            if p_text:
                fmt_p_text = format_multilingual_text(p_text, is_bold=False)
                story.append(Paragraph(fmt_p_text, body_style))
        
        doc.build(story, canvasmaker=NumberedCanvas)
        pdf_data = buffer.getvalue()
        print("PDF generated", flush=True)
        logger.info("PDF generated")
        
        safe_name = get_clean_filename(video.title, video.channel_name)
        filename = f"VideoMind_Report_{safe_name}.pdf"
        
        # Save to database (base64 encoded content)
        import base64
        report_record = Report(
            id=uuid.uuid4(),
            user_id=current_user.id,
            video_id=video.id,
            title=filename,
            content=base64.b64encode(pdf_data).decode('utf-8')
        )
        db.add(report_record)
        db.commit()
        
        print(f"[LOG] Report Creation: title={filename}, type=PDF, video_id={video.id}", flush=True)
        logger.info("Report Creation: title=%s, type=PDF, video_id=%s", filename, video.id)
        
        print("PDF returned", flush=True)
        logger.info("PDF returned")

        return Response(
            content=pdf_data,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"Failed to generate PDF: {e}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF report: {str(e)}"
        )

@router.get("/docx/{video_id}")
async def export_docx(
    video_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print("Report generation started", flush=True)
    logger.info("Report generation started")
    
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "Video not found"}
        )
        
    from api.video import self_heal_video_if_needed
    await self_heal_video_if_needed(video, db)

    has_valid_summary = False
    if video.summary:
        try:
            s_data = json.loads(video.summary)
            if isinstance(s_data, dict) and s_data.get("quick") and s_data.get("detailed") and s_data.get("executive"):
                has_valid_summary = True
        except Exception:
            pass

    if not has_valid_summary:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Summary not generated"}
        )
        
    print("Generating DOCX", flush=True)
    logger.info("Generating DOCX")
    
    chunk_count = db.query(VideoChunk).filter(VideoChunk.video_id == video.id).count()
    
    try:
        doc = Document()
        
        # Set 1-inch margins
        for section in doc.sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
            
        # COVER PAGE
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_title.paragraph_format.space_before = Pt(120)
        run_title = p_title.add_run("Video Intelligence Report")
        run_title.font.name = 'Arial'
        run_title.font.size = Pt(24)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor(26, 26, 26)
        
        p_sub = doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.space_after = Pt(80)
        run_sub = p_sub.add_run("Analysis generated by VideoMind AI")
        run_sub.font.name = 'Arial'
        run_sub.font.size = Pt(11)
        run_sub.font.color.rgb = RGBColor(102, 102, 102)
        
        # Meta Lines Helper
        def add_meta_line(label, val):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            r_lbl = p.add_run(f"{label}: ")
            r_lbl.font.bold = True
            r_lbl.font.size = Pt(11)
            r_lbl.font.name = 'Arial'
            r_val = p.add_run(val)
            r_val.font.size = Pt(11)
            r_val.font.name = 'Arial'
            
        add_meta_line("Title", video.title or "Untitled Video")
        add_meta_line("Channel", video.channel_name or "Unknown Channel")
        add_meta_line("Processed", video.created_at.strftime('%Y-%m-%d') if video.created_at else "")
        add_meta_line("Status", video.status)
        
        doc.add_page_break()
        
        # Parse Summary JSON
        try:
            summary_data = json.loads(video.summary)
        except Exception:
            summary_data = {}
            
        def add_section_heading(text):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(8)
            run = p.add_run(text)
            run.font.name = 'Arial'
            run.font.size = Pt(16)
            run.font.bold = True
            run.font.underline = True
            run.font.color.rgb = RGBColor(217, 35, 35)
            
        # EXECUTIVE SUMMARY
        add_section_heading("Executive Summary")
        exec_text = summary_data.get("executive", "")
        if exec_text:
            exec_text = exec_text.replace('\r\n', '\n')
            paragraphs = exec_text.split('\n')
            for p_text in paragraphs:
                p_text = p_text.strip()
                if p_text:
                    p = doc.add_paragraph()
                    p.paragraph_format.space_after = Pt(6)
                    run = p.add_run(p_text)
                    run.font.name = 'Arial'
                    run.font.size = Pt(10.5)
        else:
            p = doc.add_paragraph()
            run = p.add_run("No executive summary generated.")
            run.font.name = 'Arial'
            run.font.size = Pt(10.5)
            
        # QUICK SUMMARY
        add_section_heading("Quick Summary")
        quick_bullets = summary_data.get("quick", [])
        if quick_bullets:
            for bullet in quick_bullets:
                p = doc.add_paragraph(style='List Bullet')
                p.paragraph_format.space_after = Pt(4)
                run = p.add_run(bullet)
                run.font.name = 'Arial'
                run.font.size = Pt(10.5)
        else:
            p = doc.add_paragraph()
            run = p.add_run("No quick summary highlights generated.")
            run.font.name = 'Arial'
            run.font.size = Pt(10.5)
            
        # DETAILED SUMMARY
        add_section_heading("Detailed Summary")
        detailed_sections = summary_data.get("detailed", [])
        if detailed_sections:
            for section in detailed_sections:
                sec_title = section.get("title", "Overview")
                sec_desc = section.get("desc") or section.get("description") or ""
                
                p_sub = doc.add_paragraph()
                p_sub.paragraph_format.space_before = Pt(6)
                p_sub.paragraph_format.space_after = Pt(2)
                run_sub = p_sub.add_run(sec_title)
                run_sub.font.bold = True
                run_sub.font.size = Pt(11.5)
                run_sub.font.name = 'Arial'
                
                p_desc = doc.add_paragraph()
                p_desc.paragraph_format.space_after = Pt(6)
                run_desc = p_desc.add_run(sec_desc)
                run_desc.font.size = Pt(10.5)
                run_desc.font.name = 'Arial'
        else:
            p = doc.add_paragraph()
            run = p.add_run("No detailed summary sections generated.")
            run.font.name = 'Arial'
            run.font.size = Pt(10.5)
            
        # KEY INSIGHTS
        add_section_heading("Key Insights")
        key_insights = summary_data.get("key_insights", [])
        if key_insights:
            for insight in key_insights:
                p = doc.add_paragraph(style='List Bullet')
                p.paragraph_format.space_after = Pt(4)
                run = p.add_run(insight)
                run.font.name = 'Arial'
                run.font.size = Pt(10.5)
        else:
            p = doc.add_paragraph()
            run = p.add_run("No key insights generated.")
            run.font.name = 'Arial'
            run.font.size = Pt(10.5)
            
        doc.add_page_break()
        
        # TRANSCRIPT APPENDIX
        add_section_heading("Transcript Appendix")
        transcript_text = video.transcript or "No transcript available."
        
        # Limit if extremely large (e.g. 15,000 characters)
        char_limit = 15000
        if len(transcript_text) > char_limit:
            transcript_text = transcript_text[:char_limit] + "\n\n... [Transcript truncated for report length] ..."
            
        paragraphs = transcript_text.split("\n")
        for p_text in paragraphs:
            p_text = p_text.strip()
            if p_text:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(6)
                run = p.add_run(p_text)
                run.font.name = 'Arial'
                run.font.size = Pt(10.5)
        
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        docx_data = buffer.getvalue()
        
        print("Report generated successfully", flush=True)
        logger.info("Report generated successfully")
        
        safe_name = get_clean_filename(video.title, video.channel_name)
        filename = f"VideoMind_Report_{safe_name}.docx"
        
        # Save to database (base64 encoded content)
        import base64
        report_record = Report(
            id=uuid.uuid4(),
            user_id=current_user.id,
            video_id=video.id,
            title=filename,
            content=base64.b64encode(docx_data).decode('utf-8')
        )
        db.add(report_record)
        db.commit()
        
        print(f"[LOG] Report Creation: title={filename}, type=DOCX, video_id={video.id}", flush=True)
        logger.info("Report Creation: title=%s, type=DOCX, video_id=%s", filename, video.id)
        
        print(f"[LOG] DOCX Export: video_id={video.id}", flush=True)
        logger.info("DOCX Export: video_id=%s", video.id)
        
        return Response(
            content=docx_data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"Failed to generate DOCX: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate DOCX report: {str(e)}"
        )

@router.get("")
async def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print("[LOG] Analytics Queries executed: listing reports", flush=True)
    
    reports = db.query(Report).filter(Report.user_id == current_user.id).order_by(Report.created_at.desc()).all()
    results = []
    for r in reports:
        video_title = r.video.title if r.video else "Unknown Video"
        type_str = "PDF" if r.title.lower().endswith(".pdf") else "DOCX"
        results.append({
            "id": str(r.id),
            "title": r.title,
            "video_title": video_title,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "type": type_str
        })
    return results

@router.get("/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    report = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found."
        )
        
    import base64
    try:
        file_data = base64.b64decode(report.content)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to decode report content."
        )
        
    media_type = "application/pdf" if report.title.lower().endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    
    return Response(
        content=file_data,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={report.title}"}
    )

@router.delete("/{report_id}")
async def delete_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    report = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found."
        )
        
    db.delete(report)
    db.commit()
    
    print(f"[LOG] Report Deletion: id={report_id}", flush=True)
    logger.info("Report Deletion: id=%s", report_id)
    
    return {"success": True, "message": "Report successfully deleted."}
