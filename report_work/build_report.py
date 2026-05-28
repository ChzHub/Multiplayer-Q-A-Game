from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "report_work" / "assets"
OUT = ROOT / "MazGame_Final_Report.docx"
FONT = "Times New Roman"
BLUE = "1F4E79"
LIGHT = "EAF1F7"
GRAY = "666666"


def font_path(bold=False):
    return "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf"


def generate_erd():
    canvas = Image.new("RGB", (2200, 1500), "white")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.truetype(font_path(True), 46)
    header = ImageFont.truetype(font_path(True), 29)
    body = ImageFont.truetype(font_path(), 23)
    draw.text((80, 32), "MazGame Entity Relationship Diagram", fill=(24, 52, 76), font=title)

    entities = {
        "Users": ((70, 180), ["PK userID", "username", "email", "password", "role"]),
        "GameRoom": ((650, 180), ["PK roomID", "FK hostID", "roomCode", "status"]),
        "Player": ((1220, 180), ["PK playerID", "FK userID", "FK roomID", "position / score", "accuracy / status"]),
        "GameSession": ((650, 650), ["PK sessionID", "FK roomID", "totalQuestion", "currentRound", "status"]),
        "SessionQuestion": ((70, 1100), ["PK sessionQuestionID", "FK sessionID", "FK questionID", "difficulty"]),
        "Question": ((650, 1100), ["PK questionID", "content", "difficulty", "topic"]),
        "QuestionOption": ((1240, 1100), ["PK optionID", "FK questionID", "optionText", "isCorrect"]),
        "AnswerRecord": ((1220, 650), ["PK recordID", "FK sessionID", "FK playerID", "FK questionID", "answerStatus"]),
        "GameResult": ((1720, 650), ["PK resultID", "FK sessionID", "FK playerID", "finalScore", "ranking"]),
    }
    sizes = {}
    for name, (pos, fields) in entities.items():
        x, y = pos
        w = 420 if name != "GameResult" else 390
        h = 76 + 41 * len(fields)
        sizes[name] = (x, y, w, h)
        draw.rounded_rectangle((x, y, x + w, y + h), radius=12, fill=(248, 250, 253), outline=(64, 104, 141), width=3)
        draw.rectangle((x, y, x + w, y + 55), fill=(31, 78, 121))
        draw.text((x + 16, y + 12), name, fill="white", font=header)
        for index, field in enumerate(fields):
            draw.text((x + 18, y + 70 + index * 40), field, fill=(30, 30, 30), font=body)

    def edge(src, dst, label, start_side="right", end_side="left"):
        x, y, w, h = sizes[src]
        ax = x + w if start_side == "right" else x + w // 2
        ay = y + h // 2 if start_side == "right" else y + h
        x2, y2, w2, h2 = sizes[dst]
        bx = x2 if end_side == "left" else x2 + w2 // 2
        by = y2 + h2 // 2 if end_side == "left" else y2
        draw.line((ax, ay, bx, by), fill=(91, 106, 120), width=3)
        draw.polygon([(bx, by), (bx - 14, by - 8), (bx - 14, by + 8)], fill=(91, 106, 120))
        mx, my = (ax + bx) // 2, (ay + by) // 2
        draw.rectangle((mx - 42, my - 17, mx + 42, my + 17), fill="white")
        draw.text((mx - 34, my - 14), label, fill=(65, 65, 65), font=body)

    edge("Users", "GameRoom", "1 : M")
    edge("GameRoom", "Player", "1 : M")
    edge("Users", "Player", "1 : M", "bottom", "top")
    edge("GameRoom", "GameSession", "1 : M", "bottom", "top")
    edge("GameSession", "AnswerRecord", "1 : M")
    edge("AnswerRecord", "GameResult", "M : 1")
    edge("SessionQuestion", "Question", "M : 1")
    edge("Question", "QuestionOption", "1 : M")
    edge("GameSession", "SessionQuestion", "1 : M", "bottom", "top")
    path = ASSETS / "erd.png"
    canvas.save(path)
    return path


def set_font(run, size=None, bold=None, italic=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.rFonts
    fonts.set(qn("w:ascii"), FONT)
    fonts.set(qn("w:hAnsi"), FONT)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcpr.append(shd)
    shd.set(qn("w:fill"), color)


def set_cell_margin(cell, top=90, start=120, bottom=90, end=120):
    tc = cell._tc
    tcpr = tc.get_or_add_tcPr()
    tcmar = tcpr.first_child_found_in("w:tcMar")
    if tcmar is None:
        tcmar = OxmlElement("w:tcMar")
        tcpr.append(tcmar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcmar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tcmar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def fixed_table(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblpr = table._tbl.tblPr
    tblw = tblpr.find(qn("w:tblW"))
    if tblw is None:
        tblw = OxmlElement("w:tblW")
        tblpr.append(tblw)
    tblw.set(qn("w:w"), "9360")
    tblw.set(qn("w:type"), "dxa")
    tblind = tblpr.find(qn("w:tblInd"))
    if tblind is None:
        tblind = OxmlElement("w:tblInd")
        tblpr.append(tblind)
    tblind.set(qn("w:w"), "120")
    tblind.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for gridcol, width in zip(grid.gridCol_lst, widths):
        gridcol.set(qn("w:w"), str(width))
    for row_index, row in enumerate(table.rows):
        if row_index == 0:
            trpr = row._tr.get_or_add_trPr()
            if trpr.find(qn("w:tblHeader")) is None:
                trpr.append(OxmlElement("w:tblHeader"))
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width / 1440)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcw = cell._tc.get_or_add_tcPr().find(qn("w:tcW"))
            if tcw is None:
                tcw = OxmlElement("w:tcW")
                cell._tc.get_or_add_tcPr().append(tcw)
            tcw.set(qn("w:w"), str(width))
            tcw.set(qn("w:type"), "dxa")
            set_cell_margin(cell)
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.line_spacing = 1.15
                for run in paragraph.runs:
                    set_font(run, size=9.5, bold=row_index == 0)
            if row_index == 0:
                shade(cell, LIGHT)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for cell, value in zip(table.rows[0].cells, headers):
        cell.text = value
    for values in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = str(value)
    fixed_table(table, widths)
    doc.add_paragraph()
    return table


def add_para(doc, text="", style=None, bold=False, italic=False, align=None):
    p = doc.add_paragraph(style=style)
    if text:
        run = p.add_run(text)
        set_font(run, bold=bold, italic=italic)
    if align is not None:
        p.alignment = align
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(9)
    run = p.add_run(text)
    set_font(run, size=10, italic=True, color=GRAY)


def add_picture(doc, filename, width=6.2, alt_text=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    shape = p.add_run().add_picture(str(ASSETS / filename), width=Inches(width))
    shape._inline.docPr.set("descr", alt_text or filename)
    return p


def page_break(doc):
    doc.add_page_break()


def add_code(doc, code):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.right_indent = Inches(0.2)
    run = p.add_run(code)
    run.font.name = "Courier New"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Courier New")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Courier New")
    run.font.size = Pt(8.5)


def add_field(paragraph, field):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_sep.append(text)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_begin, instr, fld_sep, fld_end])
    set_font(run, size=10)


def configure(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.49)
    section.footer_distance = Inches(0.49)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal._element.rPr.rFonts.set(qn("w:ascii"), FONT)
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
    normal.font.size = Pt(12)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.5

    heading_tokens = {
        "Heading 1": (16, 14, 8),
        "Heading 2": (14, 12, 6),
        "Heading 3": (12, 9, 4),
    }
    for name, (size, before, after) in heading_tokens.items():
        style = doc.styles[name]
        style.font.name = FONT
        style._element.rPr.rFonts.set(qn("w:ascii"), FONT)
        style._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(BLUE)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.15
        style.paragraph_format.keep_with_next = True

    for style_name in ("List Bullet", "List Number"):
        style = doc.styles[style_name]
        style.font.name = FONT
        style._element.rPr.rFonts.set(qn("w:ascii"), FONT)
        style._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        style.font.size = Pt(12)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_after = Pt(4)

    header = section.header.paragraphs[0]
    header.text = "CT117-3-2-FWDD | MazGame Final Report"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        set_font(run, size=9, color=GRAY)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label = footer.add_run("Page ")
    set_font(label, size=10, color=GRAY)
    add_field(footer, "PAGE")


def build():
    ASSETS.mkdir(parents=True, exist_ok=True)
    erd = generate_erd()
    doc = Document()
    configure(doc)

    # Cover page
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("MAZGAME")
    set_font(r, size=28, bold=True, color=BLUE)
    p.paragraph_format.space_after = Pt(8)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("An Educational Hybrid Board Game for Python Control Flow")
    set_font(r, size=18, bold=True)
    p.paragraph_format.space_after = Pt(36)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("FINAL REPORT")
    set_font(r, size=16, bold=True, color=BLUE)
    p.paragraph_format.space_after = Pt(52)
    cover_rows = [
        ("Name", "[Insert Student Name]"),
        ("Student ID", "[Insert Student ID]"),
        ("Intake Code", "[Insert Intake Code]"),
        ("Subject", "CT117-3-2-FWDD Further Web Design and Development"),
        ("Project Title", "MazGame: Python Control Flow Quest"),
        ("Submission Date", "31 May 2026"),
    ]
    table = add_table(doc, ["Item", "Details"], cover_rows, [2200, 7160])
    for cell in table.rows[0].cells:
        shade(cell, BLUE)
        for run in cell.paragraphs[0].runs:
            run.font.color.rgb = RGBColor(255, 255, 255)
    add_para(doc, "Asia Pacific University of Technology and Innovation", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)

    # Contents
    page_break(doc)
    add_para(doc, "Table of Contents", style="Heading 1")
    toc_rows = [
        ("1. Introduction / Project Plan", "3"),
        ("2. Design", "5"),
        ("2.1 Entity Relationship Diagram (ERD)", "5"),
        ("2.2 Data Dictionary", "6"),
        ("2.3 Storyboard and Game Flow", "9"),
        ("3. Implementation", "10"),
        ("4. User Guidance", "13"),
        ("5. Conclusion and Future Enhancements", "16"),
        ("References", "17"),
    ]
    add_table(doc, ["Section", "Page"], toc_rows, [8200, 1160])
    add_para(doc, "Document format note: This report is prepared in Times New Roman with 12-point body text, 1.5 line spacing, justified paragraphs, numbered headings, and page footers in accordance with the assignment instructions.")

    # Introduction
    page_break(doc)
    add_para(doc, "1. Introduction / Project Plan", style="Heading 1")
    add_para(doc, "MazGame is a browser-based digital component of an educational hybrid board game designed to assess the Python programming concept of control flow. The prototype combines a physical board-and-dice activity with a Node.js web application. Players join a shared room through a displayed QR code or room code, choose or roll a difficulty value from 1 to 6, answer control-flow questions, and view positions and scores updated during the game.")
    add_para(doc, "The selected learning concept is Python control flow, including conditional decisions and loop behaviour. This concept is suitable for formative assessment because questions can vary from recognising syntax to predicting program behaviour, while immediate scoring gives learners feedback during play.")
    add_para(doc, "1.1 Objectives", style="Heading 2")
    objectives = [
        "Provide an engaging formative quiz experience focused on one Python concept: control flow.",
        "Support multiplayer room participation and a real-time leaderboard through Socket.IO communication.",
        "Store users, rooms, sessions, questions, answers, scores and final rankings in a MySQL database.",
        "Connect the physical and digital activities through a QR code shown in the waiting room.",
        "Provide responsive pages with validation, secure password hashing and session-based access control.",
    ]
    for item in objectives:
        add_para(doc, item, style="List Bullet")
    add_para(doc, "1.2 Scope and End-User Specifications", style="Heading 2")
    add_table(doc, ["User / Scope", "Specification"], [
        ("Student player", "Registers and logs in; joins a room; rolls a die or selects difficulty; answers a maximum of ten questions; views leaderboard and final result."),
        ("Host player", "Creates a room; shares QR code; selects the question topic bank; begins the game; also participates as a player."),
        ("Learning scope", "Questions assess Python control flow through six difficulty levels stored in the database."),
        ("Device scope", "Responsive browser interface for laptop, tablet or mobile screen widths."),
        ("Physical element", "A printed or physical board with player tokens and dice; the displayed QR code bridges players into the digital room."),
    ], [2200, 7160])
    add_para(doc, "1.3 Major Functions", style="Heading 2")
    add_table(doc, ["Function", "Implemented Behaviour"], [
        ("Account authentication", "Registration and login using hashed passwords with session-protected routes."),
        ("Room workflow", "Create room, join via code/QR URL, show active members, choose topic and start play."),
        ("Quiz round", "No question or timer is shown before difficulty selection; the chosen value loads a matching question and starts a ten-second timer."),
        ("Scoring", "Correct answers add the selected movement value and score; incorrect answers move back one position; timeout records a failed attempt."),
        ("Completion", "Each player answers up to ten questions; final ranking is written once remaining players complete the session."),
    ], [2400, 6960])

    # Design
    page_break(doc)
    add_para(doc, "2. Design", style="Heading 1")
    add_para(doc, "The solution separates the presentation layer (Pug views and client-side JavaScript), application logic (Express routes and real-time service), and persistence layer (MySQL tables). The database supports user recognition, reusable question content, per-session tracking and final result history.")
    add_para(doc, "2.1 Entity Relationship Diagram (ERD)", style="Heading 2")
    add_picture(doc, "erd.png", width=6.35, alt_text="Entity relationship diagram for the MazGame database.")
    add_caption(doc, "Figure 1. ERD derived from the implemented MySQL schema.")
    add_para(doc, "A user can host game rooms and can also participate through the Player association. Each room produces a game session; the session records its available question pool, answer records and calculated results. Questions contain multiple options, with correctness stored against each option.")

    page_break(doc)
    add_para(doc, "2.2 Data Dictionary", style="Heading 2")
    data = [
        ("Users", "userID", "INT (PK)", "Unique account identifier."),
        ("Users", "username / email", "VARCHAR", "Display identity and unique login email."),
        ("Users", "password / role", "VARCHAR / ENUM", "Hashed password and student or host access role."),
        ("GameRoom", "roomID / roomCode", "INT (PK) / VARCHAR", "Room identity and join code used by QR link."),
        ("GameRoom", "hostID / status", "INT (FK) / ENUM", "Room owner and waiting, playing, paused or ended state."),
        ("Player", "playerID", "INT (PK)", "Participant record within a room."),
        ("Player", "userID / roomID", "INT (FK)", "Links a user to a room."),
        ("Player", "position / score", "INT", "Board location and total correct answer score."),
        ("Player", "correctCount / answeredCount / accuracy", "INT / INT / FLOAT", "Formative performance measures."),
        ("Player", "status", "ENUM", "Active, exited or finished state."),
        ("GameSession", "sessionID / roomID", "INT (PK/FK)", "One played game belonging to a room."),
        ("GameSession", "startTime / endTime", "DATETIME", "Session timing and completion record."),
        ("GameSession", "totalQuestion / currentRound / status", "INT / INT / ENUM", "Ten-question limit, progress and state."),
        ("Question", "questionID / content", "INT (PK) / TEXT", "Question prompt."),
        ("Question", "difficulty / topic", "INT / VARCHAR", "Difficulty 1-6 and selectable topic bank."),
        ("QuestionOption", "optionID / questionID", "INT (PK/FK)", "Option identity and parent question."),
        ("QuestionOption", "optionLabel / optionText / isCorrect", "VARCHAR / BOOLEAN", "Answer display and correctness flag."),
        ("SessionQuestion", "sessionQuestionID / sessionID", "INT (PK/FK)", "Question-pool entry for a session."),
        ("SessionQuestion", "questionID / difficulty", "INT (FK) / INT", "Allowed question and lookup difficulty."),
        ("AnswerRecord", "recordID / sessionID / playerID", "INT (PK/FK)", "Submitted answer associated to game and player."),
        ("AnswerRecord", "questionID / selectedOptionID", "INT (FK)", "Question attempted and selected option."),
        ("AnswerRecord", "answerStatus / isCorrect / timeTaken", "ENUM / BOOLEAN / FLOAT", "Assessment result and response time."),
        ("AnswerRecord", "roundNumber / answeredAt", "INT / DATETIME", "Sequence and timestamp of attempt."),
        ("GameResult", "resultID / sessionID / playerID", "INT (PK/FK)", "Final result per participant."),
        ("GameResult", "finalPosition / finalScore / finalAccuracy / ranking", "INT / INT / FLOAT / INT", "Persisted leaderboard outcome."),
    ]
    add_table(doc, ["Entity", "Attribute(s)", "Data Type", "Description"], data, [1500, 2700, 1900, 3260])

    page_break(doc)
    add_para(doc, "2.3 Storyboard and Game Flow", style="Heading 2")
    add_para(doc, "The storyboard below describes the principal user path and the relationship between physical interaction and the digital assessment.")
    story = [
        ("1", "Register / Login", "Player creates or accesses an account.", "Authenticated session opens the home page."),
        ("2", "Home", "Host creates a room; students enter a room code.", "Room is created or player joins existing room."),
        ("3", "Waiting Room", "Host presents QR code for scanning on players' devices.", "Members appear in real time; host chooses bank."),
        ("4", "Question Bank", "Host selects the Python control-flow topic.", "Selected pool is assigned when the session starts."),
        ("5", "Physical Turn", "Player rolls physical die or uses digital dice/input.", "Value 1-6 determines question difficulty."),
        ("6", "Quiz Screen", "Matching question appears and ten-second timer begins.", "Answer is recorded and player moves."),
        ("7", "Leaderboard", "All clients receive score/position updates.", "Players compare progress during play."),
        ("8", "Results", "Ten turns are completed by all active players.", "Final rank and performance record are stored."),
    ]
    add_table(doc, ["Step", "Screen / Component", "Player Action", "System Response"], story, [700, 1700, 3350, 3610])
    add_para(doc, "Physical-to-digital bridge: the room QR code is the link between the shared physical play space and each participant's browser. The board token represents position physically, while the web app persists and broadcasts the authoritative score and quiz outcome.")

    # Implementation
    page_break(doc)
    add_para(doc, "3. Implementation", style="Heading 1")
    add_para(doc, "MazGame is implemented with Node.js, Express, Pug, MySQL and Socket.IO. Express routers divide authentication, room, gameplay and answer processing. Pug templates generate server-rendered pages, while browser JavaScript provides timer, dice animation, question fetching and live leaderboard behaviour.")
    add_para(doc, "3.1 Application Architecture", style="Heading 2")
    add_table(doc, ["Layer", "Files / Technology", "Responsibility"], [
        ("Presentation", "views/*.pug, public/stylesheets/style.css", "Responsive screens for account, room, question, gameplay, history and result views."),
        ("Browser interaction", "public/javascripts/game.js, waiting.js", "Dice animation, input validation workflow, timer, Socket.IO event listeners and redirects."),
        ("Server routing", "routes/auth.js, room.js, game.js, answer.js", "Request validation, database queries, state transitions and view/API responses."),
        ("Real-time service", "realtime.js, Socket.IO", "Room membership, waiting updates, leaderboard update, game start and end notifications."),
        ("Persistence", "MySQL database game_system", "Relational storage for user, gameplay, questions, answers and rankings."),
    ], [1800, 3000, 4560])
    add_para(doc, "3.2 Authentication and User Recognition", style="Heading 2")
    add_para(doc, "New registrations are stored in Users and the password is hashed using bcrypt before insertion. On login, bcrypt.compare validates the supplied password and Express Session stores the authenticated identity. The requireLogin middleware protects room, gameplay, history and answer routes, meeting the requirement for recognition and preserved user data.")
    add_code(doc, "const hashed = await bcrypt.hash(password, 10);\nreq.session.user = { userID: user.userID, username: user.username, role: user.role };")
    add_para(doc, "3.3 Room Creation, QR Integration and Question Bank", style="Heading 2")
    add_para(doc, "The host creates a GameRoom record and is automatically inserted into Player. QRCode.toDataURL generates a scannable room URL, making the browser component accessible from the physical playing area. The host selects a question topic based on Question.topic; when play starts, matching questions are copied into SessionQuestion as the session question pool and totalQuestion is limited to ten.")
    add_code(doc, "const qr = await QRCode.toDataURL(`http://localhost:3000/room/${code}/waiting`);\nINSERT INTO GameSession (roomID, startTime, totalQuestion, currentRound, status)\nVALUES (?, NOW(), ?, 1, 'playing');")

    page_break(doc)
    add_para(doc, "3.4 Difficulty-Based Quiz Interaction", style="Heading 2")
    add_para(doc, "At the beginning of a round the game interface deliberately hides the question and displays no active countdown. A player either rolls the animated digital die or enters a difficulty from 1 to 6. The client then requests a question through the API endpoint with the selected difficulty. This choice aligns the digital quiz with a physical dice turn and prevents response time from decreasing before a question is visible.")
    add_code(doc, "GET /game/:sessionID/question?difficulty=4\nSELECT q.* FROM SessionQuestion sq JOIN Question q ON sq.questionID = q.questionID\nWHERE sq.sessionID = ? AND sq.difficulty = ? AND q.questionID NOT IN (...);")
    add_para(doc, "3.5 Marking, Movement and Completion", style="Heading 2")
    add_para(doc, "Each submitted answer creates an AnswerRecord. A correct answer increases score and moves the player forward using the dice/difficulty value; an incorrect answer moves the player back by one without moving below zero. Timeout submission is also retained as an answer status. The player's cumulative accuracy is updated from correct and answered counts.")
    add_para(doc, "A player is set to finished after completing totalQuestion attempts. When there are no remaining active players below the limit, GameSession and GameRoom are changed to ended and sorted Player statistics are written into GameResult. This enables the result and history screens.")
    add_code(doc, "status = IF(answeredCount + 1 >= ?, 'finished', status)\nUPDATE GameSession SET status = 'ended', endTime = NOW(), currentRound = totalQuestion\nWHERE sessionID = ?;")
    add_para(doc, "3.6 Real-Time Multiplayer Synchronisation", style="Heading 2")
    add_para(doc, "Socket.IO clients join a room identified by roomCode. When a player joins or leaves, the waiting list is reloaded and emitted to room members. Starting the game causes waiting clients to navigate to the new session. During play, answer processing broadcasts refreshed rankings; once the session ends, all connected users are redirected to the results page.")
    add_code(doc, "io.to(roomCode).emit('gameUpdate', { leaderboard });\nio.to(roomCode).emit('gameEnded', { sessionID });")
    add_para(doc, "3.7 Validation and Responsive Interface", style="Heading 2")
    add_para(doc, "Form controls use required fields, email validation, room-code pattern validation and a bounded numeric difficulty input. Server logic separately validates difficulty values and verifies that a player belongs to the requested session. CSS converts the three-column gameplay interface into a one-column layout below 850 pixels, maintaining usability on phones and tablets.")

    # Guidance
    page_break(doc)
    add_para(doc, "4. User Guidance", style="Heading 1")
    add_para(doc, "4.1 Preparation and Physical Components", style="Heading 2")
    add_para(doc, "The game requires a device with a browser for each participant, a host device for displaying the room QR code, and a simple physical board with player tokens. A physical six-sided die may be used; the application also provides a digital animated die and a manual 1-6 difficulty input as alternatives.")
    add_para(doc, "4.2 Step-by-Step Instructions", style="Heading 2")
    steps = [
        "Register an account and log in. Select the correct role when registering as a host or student.",
        "The host selects Create Room. Other players scan the QR code or type the displayed room code on the home page.",
        "The host selects the Python control-flow question bank and presses Start Game after all participants appear in the waiting room.",
        "On each turn, roll the physical or digital die, or enter a value from 1 to 6. The number chooses the question difficulty.",
        "Read and answer the displayed question before the ten-second timer expires. Correct responses move forward by the selected value; wrong answers cause a one-step setback.",
        "Observe the real-time leaderboard while completing up to ten questions. A participant may use Exit Room to leave before completion; incomplete participation is not final-ranked.",
        "When all active players complete their questions, view the final results and later retrieve completed rankings from history.",
    ]
    for step in steps:
        add_para(doc, step, style="List Number")
    add_para(doc, "4.3 Interface Screens and Descriptions", style="Heading 2")
    add_picture(doc, "waiting.png", width=6.15, alt_text="MazGame waiting room with QR code and active player list.")
    add_caption(doc, "Figure 2. Waiting room displaying QR connection mechanism, members and host actions.")
    add_para(doc, "The waiting room represents the physical-digital connection point. Players in the same physical game area scan the QR code to enter the identical online room. Socket events update the member list without manual refresh.")

    page_break(doc)
    add_picture(doc, "game-before-roll.png", width=6.15, alt_text="MazGame game interface before dice selection with question hidden.")
    add_caption(doc, "Figure 3. Game state before a dice action: no question is revealed and no timer is running.")
    add_para(doc, "This screen ensures a fair turn: the player selects a difficulty only after reaching their turn. The sidebar communicates position and accuracy while the central question panel remains inactive.")
    add_picture(doc, "game-question.png", width=6.15, alt_text="MazGame quiz interface after difficulty selection with active timer.")
    add_caption(doc, "Figure 4. Question revealed following difficulty selection; timer and leaderboard are active.")
    add_para(doc, "After difficulty 4 is selected, a corresponding Python control-flow question appears and the countdown begins. The leaderboard allows players to compare progress immediately.")

    page_break(doc)
    add_picture(doc, "result.png", width=6.15, alt_text="MazGame final ranked result screen.")
    add_caption(doc, "Figure 5. Final ranked results persisted for completed participants.")
    add_para(doc, "The result view summarises assessment performance and game progress. It is generated after the session is marked ended and enables subsequent retrieval through answer history.")
    add_para(doc, "4.4 Operational Setup", style="Heading 2")
    add_table(doc, ["Step", "Command / Action"], [
        ("1", "Install Node.js dependencies by running npm install in the project folder."),
        ("2", "Create and configure the MySQL database game_system, then load the supplied SQL schema/data file."),
        ("3", "Check database connection values in app.js for the local MySQL environment."),
        ("4", "Start the web server with npm start or node app.js."),
        ("5", "Open http://localhost:3000 and register host and player accounts."),
    ], [850, 8510])

    # Conclusion and references
    page_break(doc)
    add_para(doc, "5. Conclusion and Future Enhancements", style="Heading 1")
    add_para(doc, "MazGame satisfies the central objective of an educational hybrid game prototype by joining a physical game activity to a digital formative assessment system. Its chosen concept is Python control flow, delivered through difficulty-based questions and immediate score consequences. The system implements account recognition, database-backed gameplay, QR code participation, responsive screens and real-time multiplayer state updates.")
    add_para(doc, "The implemented design provides a meaningful learning loop: players perform a physical or simulated dice action, answer a targeted question, receive an immediate movement outcome and monitor their comparative performance. The ten-question session limit ensures that a play session terminates and that completed results can be persisted for future viewing.")
    add_para(doc, "Future enhancements", style="Heading 2")
    enhancements = [
        "Add an administrative question-bank editor with full validated CRUD operations for lecturers.",
        "Persist the selected topic directly against each game session rather than retaining selection only during room setup.",
        "Introduce a host-controlled early-finish function that creates provisional final results when a session is stopped before ten rounds.",
        "Add automated integration tests for concurrent Socket.IO room events and game completion calculations.",
        "Develop a richer physical board layout with printed QR checkpoints and classroom analytics dashboards.",
    ]
    for item in enhancements:
        add_para(doc, item, style="List Bullet")
    add_para(doc, "References", style="Heading 1")
    refs = [
        "Asia Pacific University of Technology and Innovation. (2026). CT117-3-2-FWDD Further Web Design and Development individual assignment.",
        "Express.js. (n.d.). Routing. Retrieved May 26, 2026, from https://expressjs.com/en/guide/routing/",
        "Node.js. (n.d.). About Node.js. Retrieved May 26, 2026, from https://nodejs.org/en/about/",
        "Oracle. (2026). MySQL 8.0 reference manual. https://dev.mysql.com/doc/mysql/8.0/en/",
        "Pug. (n.d.). Getting started. Retrieved May 26, 2026, from https://pugjs.org/api/getting-started.html",
        "Socket.IO. (n.d.). Rooms. Retrieved May 26, 2026, from https://socket.io/docs/v4/rooms/",
    ]
    for ref in refs:
        p = add_para(doc, ref)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)

    doc.core_properties.title = "MazGame Final Report"
    doc.core_properties.subject = "CT117-3-2-FWDD Individual Assignment"
    doc.core_properties.author = "[Insert Student Name]"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
