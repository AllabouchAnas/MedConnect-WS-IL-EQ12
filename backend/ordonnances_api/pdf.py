import io
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

TEAL = colors.HexColor("#0D7A68")
TEAL_LIGHT = colors.HexColor("#E6F4F1")
SLATE_BG = colors.HexColor("#F8FAFC")
SLATE_BORDER = colors.HexColor("#CBD5E1")
TEXT_DARK = colors.HexColor("#111827")
TEXT_MUTED = colors.HexColor("#6B7280")
RED_ALERT = colors.HexColor("#B91C1C")
AMBER = colors.HexColor("#B45309")


def _age_from_dob(dob):
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _wrap_text(c, text, font_name, font_size, max_width):
    """Split text into lines that fit within max_width."""
    words = (text or "").split()
    lines, cur = [], ""
    for w in words:
        candidate = f"{cur} {w}".strip()
        if c.stringWidth(candidate, font_name, font_size) <= max_width:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def build_ordonnance_pdf(ordonnance):
    """Generate a realistic A4 medical prescription PDF and return bytes."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    margin = 18 * mm
    content_w = w - 2 * margin

    medecin_nom = (
        (ordonnance.medecin.get_full_name() or ordonnance.medecin.username)
        if ordonnance.medecin
        else "Dr. MedConnect"
    )
    if not medecin_nom.lower().startswith("dr"):
        medecin_nom = f"Dr. {medecin_nom}"

    patient = ordonnance.patient
    civ = "M." if patient.sexe == "M" else "Mme" if patient.sexe == "F" else ""
    patient_full = f"{civ} {patient.prenom} {patient.nom}".strip()
    age = _age_from_dob(patient.date_naissance)
    dob_str = patient.date_naissance.strftime("%d/%m/%Y") if patient.date_naissance else "—"
    age_str = f"{dob_str} ({age} ans)" if age is not None else dob_str

    c.setTitle(f"Ordonnance ORD-{ordonnance.id:04d} - {patient.prenom} {patient.nom}")
    c.setAuthor(medecin_nom)

    # Top accent bar
    c.setFillColor(TEAL)
    c.rect(0, h - 6 * mm, w, 6 * mm, stroke=0, fill=1)

    # Header — Doctor & Clinic info (left)
    y = h - 18 * mm
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(margin, y, medecin_nom)

    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(margin, y - 5.5 * mm, "Docteur en Médecine · Médecine Générale")

    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 8.5)
    c.drawString(margin, y - 10.5 * mm, "Diplômé de la Faculté de Médecine et de Pharmacie")
    c.drawString(margin, y - 15 * mm, "Cabinet Médical MedConnect · Avenue Hassan II, Imm. Al Amal, Agadir")
    c.drawString(margin, y - 19.5 * mm, "Tél : +212 528 84 12 34  ·  INPE : 0412895  ·  Ordre N° 1842")

    # Header — Medical cross emblem & Reference (right)
    rx_box_x = w - margin - 13 * mm
    rx_box_y = y - 3 * mm
    c.setFillColor(TEAL)
    c.roundRect(rx_box_x, rx_box_y, 13 * mm, 13 * mm, 2.5 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.rect(rx_box_x + 5.2 * mm, rx_box_y + 2.5 * mm, 2.6 * mm, 8 * mm, stroke=0, fill=1)
    c.rect(rx_box_x + 2.5 * mm, rx_box_y + 5.2 * mm, 8 * mm, 2.6 * mm, stroke=0, fill=1)

    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica", 9.5)
    c.drawRightString(w - margin, y - 10.5 * mm, f"Agadir, le {ordonnance.date.strftime('%d/%m/%Y')}")
    c.setFont("Helvetica-Bold", 9.5)
    c.drawRightString(w - margin, y - 15.2 * mm, f"Ordonnance N° ORD-{ordonnance.id:04d}")

    status_txt = "VALIDÉE" if ordonnance.est_validee else "BROUILLON"
    c.setFillColor(TEAL if ordonnance.est_validee else AMBER)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawRightString(w - margin, y - 19.8 * mm, f"Statut : {status_txt}")

    # Header divider
    y -= 24.5 * mm
    c.setStrokeColor(TEAL)
    c.setLineWidth(1.5)
    c.line(margin, y, w - margin, y)

    # Patient identification card
    y -= 5 * mm
    card_h = 26 * mm
    c.setFillColor(SLATE_BG)
    c.setStrokeColor(SLATE_BORDER)
    c.setLineWidth(0.8)
    c.roundRect(margin, y - card_h, content_w, card_h, 2 * mm, stroke=1, fill=1)
    # Left teal stripe
    c.setFillColor(TEAL)
    c.rect(margin, y - card_h, 2.2 * mm, card_h, stroke=0, fill=1)

    px = margin + 6 * mm
    col2_x = margin + content_w * 0.54
    py = y - 6.5 * mm

    c.setFillColor(TEXT_DARK)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(px, py, "Patient(e) :")
    c.setFont("Helvetica", 9.5)
    c.drawString(px + 22 * mm, py, patient_full)

    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(col2_x, py, "CIN :")
    c.setFont("Helvetica", 9.5)
    c.drawString(col2_x + 12 * mm, py, patient.cin)

    py -= 6.5 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(px, py, "Né(e) le :")
    c.setFont("Helvetica", 9)
    c.drawString(px + 22 * mm, py, age_str)

    c.setFont("Helvetica-Bold", 9)
    c.drawString(col2_x, py, "Tél :")
    c.setFont("Helvetica", 9)
    c.drawString(col2_x + 12 * mm, py, f"{patient.telephone}  ·  GS : {patient.groupe_sanguin or '—'}")

    py -= 6.5 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(px, py, "Allergies :")
    if patient.allergies:
        c.setFillColor(RED_ALERT)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(px + 22 * mm, py, f"⚠ {patient.allergies}")
    else:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica-Oblique", 9)
        c.drawString(px + 22 * mm, py, "Aucune allergie connue")

    # Title + Rp/
    y -= card_h + 12 * mm
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(w / 2, y, "ORDONNANCE MÉDICALE")

    c.setStrokeColor(TEAL_LIGHT)
    c.setLineWidth(1)
    c.line(margin + 35 * mm, y - 3 * mm, w - margin - 35 * mm, y - 3 * mm)

    y -= 11 * mm
    c.setFillColor(TEAL)
    c.setFont("Times-BoldItalic", 18)
    c.drawString(margin, y, "Rp/")

    # Prescription lines
    y -= 8 * mm
    lignes = list(ordonnance.lignes.all())
    if not lignes:
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(margin + 6 * mm, y, "Aucun médicament prescrit sur cette ordonnance.")
    else:
        for idx, ligne in enumerate(lignes, start=1):
            if y < 65 * mm:
                c.showPage()
                y = h - 25 * mm
            c.setFillColor(TEXT_DARK)
            c.setFont("Helvetica-Bold", 11)
            med_line = f"{idx}.  {ligne.medicament}"
            c.drawString(margin + 4 * mm, y, med_line)

            # Dosage pill/text right after medication
            med_w = c.stringWidth(med_line, "Helvetica-Bold", 11)
            c.setFillColor(TEAL)
            c.setFont("Helvetica-Bold", 10.5)
            c.drawString(margin + 7 * mm + med_w, y, f"—  {ligne.dosage}")

            y -= 5.5 * mm
            c.setFillColor(colors.HexColor("#374151"))
            c.setFont("Helvetica", 9.8)
            poso_txt = f"{ligne.posologie}  ·  Pendant {ligne.duree_jours} jour(s)"
            for wrapped in _wrap_text(c, poso_txt, "Helvetica", 9.8, content_w - 14 * mm):
                c.drawString(margin + 10 * mm, y, wrapped)
                y -= 4.8 * mm

            # Subtle dashed divider
            y -= 1.5 * mm
            c.setStrokeColor(colors.HexColor("#E5E7EB"))
            c.setDash(2, 2)
            c.setLineWidth(0.6)
            c.line(margin + 4 * mm, y, w - margin - 4 * mm, y)
            c.setDash()
            y -= 6.5 * mm

    # Doctor official stamp & signature (bottom right)
    stamp_w = 60 * mm
    stamp_h = 28 * mm
    stamp_x = w - margin - stamp_w
    stamp_y = 32 * mm

    c.setFillColor(TEAL_LIGHT)
    c.setStrokeColor(TEAL)
    c.setLineWidth(1.2)
    c.roundRect(stamp_x, stamp_y, stamp_w, stamp_h, 2.5 * mm, stroke=1, fill=1)

    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(stamp_x + stamp_w / 2, stamp_y + stamp_h - 6.5 * mm, medecin_nom)
    c.setFont("Helvetica", 7.8)
    c.drawCentredString(stamp_x + stamp_w / 2, stamp_y + stamp_h - 11 * mm, "Médecin Généraliste · INPE 0412895")
    c.setFont("Helvetica-Oblique", 7.5)
    c.drawCentredString(stamp_x + stamp_w / 2, stamp_y + stamp_h - 15.5 * mm, "Cachet & Signature")

    # Simple vector signature flourish
    c.setStrokeColor(TEAL)
    c.setLineWidth(1.1)
    p = c.beginPath()
    sx, sy = stamp_x + 14 * mm, stamp_y + 5.5 * mm
    p.moveTo(sx, sy)
    p.curveTo(sx + 8 * mm, sy + 6 * mm, sx + 12 * mm, sy - 2 * mm, sx + 20 * mm, sy + 4 * mm)
    p.curveTo(sx + 25 * mm, sy + 7 * mm, sx + 28 * mm, sy + 1 * mm, sx + 34 * mm, sy + 3 * mm)
    c.drawPath(p, stroke=1, fill=0)

    # Bottom legal footer
    c.setStrokeColor(SLATE_BORDER)
    c.setLineWidth(0.6)
    c.line(margin, 20 * mm, w - margin, 20 * mm)
    c.setFillColor(TEXT_MUTED)
    c.setFont("Helvetica", 7.5)
    c.drawString(
        margin,
        15.5 * mm,
        "À présenter au pharmacien · Ne pas dépasser la posologie prescrite sans avis médical.",
    )
    c.drawRightString(
        w - margin,
        15.5 * mm,
        f"MedConnect · ORD-{ordonnance.id:04d} · Éditée le {date.today().strftime('%d/%m/%Y')}",
    )

    c.showPage()
    c.save()
    return buf.getvalue()
