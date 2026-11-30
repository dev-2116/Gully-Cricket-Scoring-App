"""Generate crisp PNG and PDF match scorecards offline using Pillow."""

from __future__ import annotations

from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

from engine.analytics import rank_best_performers
from engine.models import InningsState, MatchState


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf"]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def render_scorecard_image(match: MatchState) -> Image.Image:
    """Render a clean, high-resolution scorecard image for PNG/PDF export."""
    width = 1100
    pad = 44

    # Estimate dynamic height based on innings rows
    def _inn_rows(inn: InningsState | None) -> int:
        if inn is None:
            return 0
        bat_count = len([b for b in inn.batters.values() if b.balls > 0 or b.runs > 0 or b.is_out or b.is_retired_hurt])
        bowl_count = len([bw for bw in inn.bowlers.values() if bw.legal_balls > 0 or bw.wides > 0 or bw.no_balls > 0])
        return max(1, bat_count) + max(1, bowl_count) + 5

    total_rows = _inn_rows(match.innings_1) + _inn_rows(match.innings_2)
    height = max(720, 360 + total_rows * 34)

    img = Image.new("RGB", (width, height), "#F4F7F5")
    draw = ImageDraw.Draw(img)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(20, bold=False)
    f_h2 = _load_font(22, bold=True)
    f_bold = _load_font(17, bold=True)
    f_reg = _load_font(16, bold=False)
    f_small = _load_font(14, bold=False)

    # Header Banner
    draw.rectangle([0, 0, width, 138], fill="#0F7B45")
    draw.text((pad, 26), f"{match.team_a} vs {match.team_b}", font=f_title, fill="#FFFFFF")
    result_line = match.result_text or f"{match.total_overs} Overs Match"
    draw.text((pad, 74), result_line, font=f_sub, fill="#D1FAE5")
    draw.text((width - pad - 240, 34), f"Overs: {match.total_overs}  •  Gully Cricket", font=f_small, fill="#A7F3D0")

    y = 160

    # POTM Banner
    performers = rank_best_performers(match)
    if performers:
        potm = performers[0]
        draw.rounded_rectangle([pad, y, width - pad, y + 58], radius=10, fill="#ECFDF5", outline="#0F7B45", width=2)
        draw.text(
            (pad + 18, y + 16),
            f"Player of the Match: {potm.name} ({potm.team})  —  {potm.summary}  [{potm.points} pts]",
            font=f_bold,
            fill="#065F46",
        )
        y += 78

    # Innings Sections
    for idx, inn in enumerate((match.innings_1, match.innings_2), start=1):
        if inn is None:
            continue

        # Innings Title Bar
        draw.rounded_rectangle([pad, y, width - pad, y + 44], radius=8, fill="#1F2937")
        draw.text(
            (pad + 16, y + 10),
            f"Innings {idx}: {inn.batting_team}  —  {inn.total_runs}/{inn.wickets} ({inn.overs_str} ov)",
            font=f_h2,
            fill="#FFFFFF",
        )
        draw.text(
            (width - pad - 210, y + 13),
            f"CRR: {inn.crr:.2f}  |  Extras: {inn.total_extras}",
            font=f_small,
            fill="#D1D5DB",
        )
        y += 54

        # Batting Header
        draw.rectangle([pad, y, width - pad, y + 30], fill="#E5E7EB")
        draw.text((pad + 12, y + 6), "BATTER", font=f_bold, fill="#374151")
        draw.text((pad + 330, y + 6), "DISMISSAL", font=f_bold, fill="#374151")
        draw.text((pad + 640, y + 6), "R", font=f_bold, fill="#374151")
        draw.text((pad + 710, y + 6), "B", font=f_bold, fill="#374151")
        draw.text((pad + 780, y + 6), "4s", font=f_bold, fill="#374151")
        draw.text((pad + 850, y + 6), "6s", font=f_bold, fill="#374151")
        draw.text((pad + 920, y + 6), "SR", font=f_bold, fill="#374151")
        y += 32

        bat_list = sorted(inn.batters.values(), key=lambda x: x.order)
        for b in bat_list:
            if b.balls == 0 and b.runs == 0 and not b.is_out and not b.is_retired_hurt:
                continue
            draw.rectangle([pad, y, width - pad, y + 29], fill="#FFFFFF")
            draw.line([pad, y + 29, width - pad, y + 29], fill="#E5E7EB", width=1)
            draw.text((pad + 12, y + 5), _truncate(b.name, 26), font=f_bold if not b.is_out else f_reg, fill="#111827")
            draw.text((pad + 330, y + 5), _truncate(b.dismissal_text, 28), font=f_small, fill="#4B5563")
            draw.text((pad + 640, y + 5), str(b.runs), font=f_bold, fill="#111827")
            draw.text((pad + 710, y + 5), str(b.balls), font=f_reg, fill="#374151")
            draw.text((pad + 780, y + 5), str(b.fours), font=f_reg, fill="#374151")
            draw.text((pad + 850, y + 5), str(b.sixes), font=f_reg, fill="#374151")
            draw.text((pad + 920, y + 5), f"{b.strike_rate:.1f}", font=f_reg, fill="#374151")
            y += 30

        # Extras line
        draw.text(
            (pad + 12, y + 6),
            f"Extras: {inn.total_extras} (WD {inn.extras_wides}, NB {inn.extras_no_balls}, B {inn.extras_byes}, LB {inn.extras_leg_byes})",
            font=f_small,
            fill="#4B5563",
        )
        y += 32

        # Bowling Header
        draw.rectangle([pad, y, width - pad, y + 30], fill="#E5E7EB")
        draw.text((pad + 12, y + 6), "BOWLER", font=f_bold, fill="#374151")
        draw.text((pad + 560, y + 6), "O", font=f_bold, fill="#374151")
        draw.text((pad + 650, y + 6), "R", font=f_bold, fill="#374151")
        draw.text((pad + 740, y + 6), "W", font=f_bold, fill="#374151")
        draw.text((pad + 830, y + 6), "ECON", font=f_bold, fill="#374151")
        y += 32

        for bw in inn.bowlers.values():
            if bw.legal_balls == 0 and bw.wides == 0 and bw.no_balls == 0:
                continue
            draw.rectangle([pad, y, width - pad, y + 29], fill="#FFFFFF")
            draw.line([pad, y + 29, width - pad, y + 29], fill="#E5E7EB", width=1)
            draw.text((pad + 12, y + 5), _truncate(bw.name, 30), font=f_reg, fill="#111827")
            draw.text((pad + 560, y + 5), bw.overs_str, font=f_reg, fill="#374151")
            draw.text((pad + 650, y + 5), str(bw.runs_conceded), font=f_reg, fill="#374151")
            draw.text((pad + 740, y + 5), str(bw.wickets), font=f_bold, fill="#0F7B45" if bw.wickets > 0 else "#374151")
            draw.text((pad + 830, y + 5), f"{bw.economy:.2f}", font=f_reg, fill="#374151")
            y += 30

        y += 24

    # Crop any extra unused bottom whitespace cleanly
    final_height = max(480, min(height, y + 24))
    return img.crop((0, 0, width, final_height))


def export_scorecard_png(match: MatchState) -> bytes:
    img = render_scorecard_image(match)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def export_scorecard_pdf(match: MatchState) -> bytes:
    img = render_scorecard_image(match).convert("RGB")
    buf = BytesIO()
    img.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()
