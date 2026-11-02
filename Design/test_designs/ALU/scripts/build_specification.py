"""Create the ALU specification and figures from RTL definitions and simulation evidence.

Run using the bundled document Python reported by load_workspace_dependencies.
Run run_validation.py first so the timing figures and results are current.
"""
import csv
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = Path(__file__).resolve().parents[1]
DOCS = BASE / 'docs'
ASSETS = DOCS / 'assets'
NAVY, BLUE, TEAL = '#17324d', '#235f96', '#067a77'
PALE, INK, MUTED = '#edf3f8', '#172338', '#5b6b7c'
FONT_DIR = Path('C:/Windows/Fonts')


def font(size, bold=False):
    return ImageFont.truetype(str(FONT_DIR / ('calibrib.ttf' if bold else 'calibri.ttf')), size)


def label(draw, xy, text, size=34, fill=INK, bold=False, anchor='mm'):
    draw.multiline_text(xy, text, font=font(size, bold), fill=fill, anchor=anchor,
                        align='center', spacing=8)


def arrow(draw, points, color=BLUE, width=5):
    draw.line(points, fill=color, width=width, joint='curve')
    x, y = points[-1]
    px, py = points[-2]
    if abs(x - px) >= abs(y - py):
        sign = 1 if x > px else -1
        tip = [(x, y), (x - sign * 17, y - 11), (x - sign * 17, y + 11)]
    else:
        sign = 1 if y > py else -1
        tip = [(x, y), (x - 11, y - sign * 17), (x + 11, y - sign * 17)]
    draw.polygon(tip, fill=color)


def box(draw, bounds, title, subtitle='', color=BLUE):
    draw.rounded_rectangle(bounds, radius=16, fill=PALE, outline=color, width=4)
    x0, y0, x1, y1 = bounds
    label(draw, ((x0 + x1) / 2, (y0 + y1) / 2 - (23 if subtitle else 0)), title, 38, color, True)
    if subtitle:
        label(draw, ((x0 + x1) / 2, (y0 + y1) / 2 + 34), subtitle, 29, INK)


def block_diagram():
    im = Image.new('RGB', (1800, 1040), 'white')
    d = ImageDraw.Draw(im)
    label(d, (900, 35), 'ALU architecture and retained transaction state', 44, NAVY, True)
    box(d, (40, 370, 285, 565), 'Request', 'valid ready\nop a b tag')
    box(d, (365, 325, 660, 590), 'Input registers', 'captured only\non acceptance')
    box(d, (770, 145, 1175, 275), 'Arithmetic', 'shared add and subtract')
    box(d, (770, 305, 1175, 435), 'Logic', 'AND OR XOR NOT PASSB')
    box(d, (770, 465, 1175, 595), 'Shifter', 'logical arithmetic rotate')
    box(d, (770, 625, 1175, 755), 'Comparator', 'signed and unsigned')
    box(d, (770, 805, 1175, 955), 'Iterative multiplier', 'WIDTH update cycles', TEAL)
    box(d, (1290, 335, 1510, 630), 'Result select', 'NZCV\nillegal decode')
    box(d, (1580, 335, 1770, 630), 'Response', 'registered\nheld on stall')
    arrow(d, [(285, 465), (365, 465)])
    arrow(d, [(660, 455), (710, 455), (710, 210), (770, 210)])
    for y in [370, 530, 690, 880]:
        arrow(d, [(710, 455), (710, y), (770, y)])
    for y in [210, 370, 530, 690, 880]:
        arrow(d, [(1175, y), (1230, y), (1230, 485), (1290, 485)])
    arrow(d, [(1510, 485), (1580, 485)])
    box(d, (50, 95, 650, 260), 'Sequential controller', 'IDLE  EXEC  MUL_WAIT  RESP', TEAL)
    arrow(d, [(505, 260), (505, 325)], TEAL)
    arrow(d, [(650, 105), (1390, 105), (1390, 335)], TEAL)
    label(d, (1000, 80), 'select and capture enables', 29, TEAL)
    label(d, (350, 730), 'clk_i   rst_ni   flush_i\ncontrol the sequential units', 33, MUTED)
    label(d, (1500, 810), 'resp_valid_o and resp_ready_i\ncomplete the transaction\n\nOne outstanding request', 32, MUTED)
    im.save(ASSETS / 'block_diagram.png')


def state_diagram():
    im = Image.new('RGB', (1800, 930), 'white')
    d = ImageDraw.Draw(im)
    label(d, (900, 45), 'Controller states and transition conditions', 44, NAVY, True)
    box(d, (120, 200, 510, 385), 'IDLE  00', 'request ready')
    box(d, (1150, 200, 1570, 385), 'EXEC  01', 'decode captured request')
    box(d, (1150, 650, 1570, 835), 'MUL_WAIT  10', 'wait for multiply_done')
    box(d, (120, 650, 510, 835), 'RESP  11', 'response valid')
    arrow(d, [(510, 290), (1150, 290)])
    label(d, (830, 245), 'req_valid and req_ready', 33, BLUE)
    arrow(d, [(1360, 385), (1360, 650)])
    label(d, (1565, 515), 'multiply\nopcode', 32, BLUE)
    arrow(d, [(1150, 740), (510, 740)])
    label(d, (830, 690), 'multiply_done', 34, BLUE)
    arrow(d, [(315, 650), (315, 385)])
    label(d, (130, 505), 'resp_ready', 31, BLUE)
    arrow(d, [(1150, 350), (770, 515), (510, 685)], TEAL)
    label(d, (830, 360), 'fast or illegal opcode', 33, TEAL)
    label(d, (890, 870), 'Otherwise stay in the same state   Reset or flush returns every state to IDLE', 32, MUTED)
    arrow(d, [(315, 120), (315, 200)], TEAL)
    label(d, (670, 120), 'reset or flush   cancel pending work', 31, TEAL)
    im.save(ASSETS / 'state_diagram.png')


def waveform(rows, indices, title, filename):
    # These are actual post-edge samples, with pre-edge transfer events recorded
    # separately by the testbench. Compressed cycles are explicitly labelled.
    signals = [('state', 'State'), ('req_valid', 'req_valid_i'), ('req_ready', 'req_ready_o'),
               ('accepted', 'Request accepted'), ('resp_valid', 'resp_valid_o'),
               ('resp_ready', 'resp_ready_i'), ('retired', 'Response consumed'),
               ('flush', 'flush_i'), ('result', 'Valid result')]
    width, height = 1900, 1010
    im = Image.new('RGB', (width, height), 'white')
    d = ImageDraw.Draw(im)
    label(d, (width / 2, 42), title, 42, NAVY, True)
    label(d, (width / 2, 94), 'Actual samples 1 ns after rising edges   Transfer events use values at the edge', 28, MUTED)
    left, right, top, pitch = 350, 1860, 180, 79
    cell = (right - left) / len(indices)
    for col, idx in enumerate(indices):
        x = left + col * cell
        d.line((x, top - 25, x, 910), fill='#d9e3ec', width=2)
        label(d, (x + cell / 2, 140), f'{int(rows[idx]["time_ps"]) // 1000} ns', 27, MUTED)
    states = ['IDLE', 'EXEC', 'WAIT', 'RESP']
    for line, (key, name) in enumerate(signals):
        y = top + line * pitch
        label(d, (left - 25, y + 22), name, 31, INK, anchor='rm')
        if key in ('state', 'result'):
            values = [states[int(rows[idx][key])] if key == 'state' else
                      (rows[idx][key].upper() if rows[idx]['resp_valid'] == '1' else '--') for idx in indices]
            start = 0
            while start < len(values):
                end = start + 1
                while end < len(values) and values[end] == values[start]:
                    end += 1
                x0, x1 = left + start * cell + 2, left + end * cell - 2
                d.rounded_rectangle((x0, y, x1, y + 48), radius=7, fill=PALE, outline=BLUE, width=2)
                label(d, ((x0 + x1) / 2, y + 23), values[start], 29 if end - start > 1 else 25, BLUE, True)
                start = end
        else:
            last = None
            for col, idx in enumerate(indices):
                x0, x1 = left + col * cell, left + (col + 1) * cell
                high = rows[idx][key] == '1'
                yy = y + (3 if high else 45)
                if high:
                    d.rectangle((x0, y + 3, x1, y + 45), fill='#e1f4f1')
                if last is not None:
                    d.line((x0, last, x0, yy), fill=TEAL, width=4)
                d.line((x0, yy, x1, yy), fill=TEAL, width=4)
                last = yy
    gaps = [(indices[i], indices[i + 1]) for i in range(len(indices) - 1) if indices[i + 1] != indices[i] + 1]
    note = 'Consecutive samples shown' if not gaps else 'Compressed timeline   Omitted intermediate cycles retain the same WAIT state'
    label(d, (width / 2, 960), note, 30, MUTED)
    im.save(ASSETS / filename)


def shade(cell, color):
    props = cell._tc.get_or_add_tcPr()
    fill = OxmlElement('w:shd')
    fill.set(qn('w:fill'), color)
    props.append(fill)


def table(doc, headings, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(headings))
    t.style = 'Table Grid'
    t.autofit = False
    for cell, heading in zip(t.rows[0].cells, headings):
        cell.text = heading
        shade(cell, '17324D')
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
    header = OxmlElement('w:tblHeader')
    t.rows[0]._tr.get_or_add_trPr().append(header)
    for index, values in enumerate(rows):
        cells = t.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = str(value)
            if index % 2 == 0:
                shade(cell, 'F0F4F8')
    for row in t.rows:
        trpr = row._tr.get_or_add_trPr()
        prevent = OxmlElement('w:cantSplit')
        trpr.append(prevent)
        if widths:
            for cell, w in zip(row.cells, widths):
                cell.width = Inches(w)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.line_spacing = 1.04
                for run in p.runs:
                    run.font.size = Pt(size)
    return t


def paragraph(doc, text, style=None):
    return doc.add_paragraph(text, style)


def heading(doc, text, level=1):
    return doc.add_heading(text, level)


def picture(doc, name, caption, width=6.75):
    doc.add_picture(str(ASSETS / name), width=Inches(width))
    p = doc.add_paragraph(caption)
    p.style = doc.styles['Caption']
    p.paragraph_format.keep_with_next = False


def new_page(doc, title):
    doc.add_page_break()
    heading(doc, title)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    summary = json.loads((BASE / 'build/validation_summary.json').read_text())
    if any(item['status'] != 'PASS' for item in summary['checks']):
        raise RuntimeError('Specification requires a passing validation run')
    for relative, expected_hash in summary['source_sha256'].items():
        if hashlib.sha256((BASE / relative).read_bytes()).hexdigest() != expected_hash:
            raise RuntimeError(f'{relative} changed after validation; rerun the regression')
    (DOCS / 'validation_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    rows = list(csv.DictReader((BASE / 'build/timing_demo.csv').open()))
    accepts = [i for i, row in enumerate(rows) if row['accepted'] == '1']
    retires = [i for i, row in enumerate(rows) if row['retired'] == '1']
    flush_idx = next(i for i, row in enumerate(rows) if row['flush'] == '1')
    assert len(accepts) == 4 and len(retires) == 3
    assert retires[0] - accepts[0] == 5
    mul_valid = next(i for i in range(accepts[1], len(rows)) if rows[i]['resp_valid'] == '1')
    assert mul_valid - accepts[1] == 34
    block_diagram()
    state_diagram()
    waveform(rows, list(range(accepts[0] - 1, retires[0] + 2)), 'ADD with response backpressure', 'wave_add_stall.png')
    mul_indices = [accepts[1] - 1, accepts[1], accepts[1] + 1, accepts[1] + 2,
                   mul_valid - 2, mul_valid - 1, mul_valid, retires[1], retires[1] + 1]
    waveform(rows, mul_indices, 'Signed high multiply with fixed iteration latency', 'wave_multiply.png')
    waveform(rows, list(range(accepts[2] - 1, flush_idx + 4)), 'Flush cancels an in flight multiply', 'wave_flush.png')

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)
    section.top_margin = section.bottom_margin = Inches(0.65)
    section.left_margin = section.right_margin = Inches(0.7)
    normal = doc.styles['Normal']
    normal.font.name = 'Calibri'
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10
    for style, size in [('Title', 28), ('Heading 1', 21), ('Heading 2', 14)]:
        doc.styles[style].font.name = 'Calibri'
        doc.styles[style].font.size = Pt(size)
        doc.styles[style].font.color.rgb = RGBColor.from_string('000000' if style == 'Title' else '17324D')
    # The default Word template carries a blue paragraph rule in Title.
    # Remove it from style definitions rather than hiding it with white text.
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    doc.styles['Caption'].font.size = Pt(9)
    doc.styles['Caption'].font.color.rgb = RGBColor.from_string('526174')
    header = section.header.paragraphs[0]
    header.text = 'MODULAR ALU    |    HARDWARE DESIGN SPECIFICATION    |    REVISION 1.0'
    header.runs[0].font.size = Pt(8)
    header.runs[0].font.color.rgb = RGBColor.from_string('526174')
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = footer.add_run('Page ')
    r.font.size = Pt(8)
    f = OxmlElement('w:fldSimple')
    f.set(qn('w:instr'), 'PAGE')
    footer._p.append(f)
    doc.core_properties.title = 'Modular ALU Hardware Design Specification'
    doc.core_properties.subject = 'Architecture interfaces operations timing and verification'
    doc.core_properties.author = 'Hardware Engineering'

    doc.add_paragraph('Modular ALU\nHardware Design Specification', 'Title')
    paragraph(doc, 'Revision 1.0    30 October 2026    Top module alu_top')
    paragraph(doc, 'This specification defines a synthesizable, single issue ALU for integration into a synchronous digital system. It covers the modular datapath, ready and valid protocol, operation semantics, control states, exact cycle latency, cancellation behavior, and executable verification evidence. The implementation provides a registered response and one outstanding transaction.')
    picture(doc, 'block_diagram.png', 'Figure 1  Combinational units are selected by captured opcode. The controller and multiplier retain sequential state.')
    table(doc, ['Design property', 'Contract'], [
        ('Supported data widths', '8  16  32  64 bits; default 32'),
        ('Transaction identity', 'TAG_WIDTH is positive; default 8 bits; returned without modification'),
        ('Operation set', '19 legal operations; 13 reserved encodings return an illegal response'),
        ('Clock and cancellation', 'One rising edge clock; active low asynchronous reset; active high synchronous flush'),
        ('Validation status', f'{summary["total_transactions"]} checked transactions and {summary["total_cancellations"]} cancellations; structural checks pass at all four widths')
    ], [1.8, 4.9])

    new_page(doc, '1 Scope and integration contract')
    paragraph(doc, 'The ALU is a reusable integer execution block with separate combinational arithmetic, logic, compare, and shift units and an iterative sequential multiplier. It is intended to provide realistic hierarchical connectivity and state for RTL tracing as well as a clear integration interface.')
    heading(doc, 'Parameters and supported configurations', 2)
    table(doc, ['Parameter', 'Default', 'Constraint'], [('WIDTH', '32', 'Exactly 8, 16, 32, or 64'), ('TAG_WIDTH', '8', 'Integer greater than zero; functional regression uses the default value')], [1.3, 0.8, 4.6])
    heading(doc, 'Request and response rules', 2)
    for text in [
        'A request is accepted only when req_valid_i and req_ready_o are both high at a rising clock edge. All request fields are captured on that edge.',
        'The source holds opcode, operands, and tag stable while asserting valid until acceptance. The ALU ignores changes to request fields while busy.',
        'A response is consumed only when resp_valid_o and resp_ready_i are both high at a rising edge. The entire response payload remains stable during a valid response stall.',
        'Only one transaction may be outstanding. There is no same edge response retirement and next request acceptance. busy_o includes execution and a stalled response.',
        'rst_ni and flush_i mask both request ready and response valid. Flush cancels pending work at the next rising edge; reset clears it asynchronously. A canceled request produces no response.'
    ]:
        paragraph(doc, text, 'List Bullet')
    heading(doc, 'Integration assumptions and limits', 2)
    paragraph(doc, 'All functional inputs except reset are synchronous to clk_i. Reset assertion is asynchronous; its deassertion must be synchronized by the surrounding system. The block has no clock domain crossing logic, clock gating cells, divider, saturation, floating point, CSR interface, queue, or transaction reordering.')
    paragraph(doc, 'Production readiness requires target library timing constraints, static timing analysis, reset domain review, power analysis, and project signoff. The included simulation and synthesis checks establish the stated functional contract; they are not physical implementation or safety certification.')

    new_page(doc, '2 External interface')
    paragraph(doc, 'All ports belong to alu_top. W denotes WIDTH and T denotes TAG_WIDTH. Response payload values are meaningful only when resp_valid_o is high; otherwise they may retain a previous transaction.')
    table(doc, ['Port', 'Direction and width', 'Meaning'], [
        ('clk_i', 'Input  1', 'Rising edge functional clock'),
        ('rst_ni', 'Input  1', 'Active low asynchronous reset'),
        ('flush_i', 'Input  1', 'Active high cancellation; synchronous state clear'),
        ('req_valid_i', 'Input  1', 'Source presents a request'),
        ('req_ready_o', 'Output  1', 'Idle and not reset or flushed'),
        ('req_opcode_i', 'Input  5', 'Unsigned operation encoding 0x00 through 0x1F'),
        ('req_a_i', 'Input  W', 'First operand bit vector'),
        ('req_b_i', 'Input  W', 'Second operand or shift amount'),
        ('req_tag_i', 'Input  T', 'Opaque transaction identity'),
        ('resp_valid_o', 'Output  1', 'Response registers contain a valid transaction'),
        ('resp_ready_i', 'Input  1', 'Consumer may accept the response'),
        ('resp_result_o', 'Output  W', 'Selected operation result'),
        ('resp_flags_o', 'Output  4', 'Bit positions 3 through 0 are N Z C V'),
        ('resp_tag_o', 'Output  T', 'Captured request tag'),
        ('resp_illegal_o', 'Output  1', 'Request used a reserved opcode'),
        ('busy_o', 'Output  1', 'Controller state is not IDLE')
    ], [1.65, 1.25, 3.8], 9.5)
    heading(doc, 'Payload stability and priorities', 2)
    paragraph(doc, 'Priority is asynchronous reset, then synchronous flush, then normal state transitions. During RESP, the result, flags, tag, and illegal indication do not change until retirement or cancellation. Reset and flush clear these registers to zero. The N and Z flags after reset are therefore zero; they are not interpreted as a computed zero result because response valid is low.')
    paragraph(doc, 'flush_i can make ready and valid low before the sampling edge. busy_o reflects the registered state and therefore clears after a flush edge, or immediately after asynchronous reset propagates.')

    new_page(doc, '3 Operation encoding and result semantics')
    paragraph(doc, 'Arithmetic wraps modulo 2 to the power W. Shift and rotate amounts use only req_b_i[$clog2(WIDTH)-1:0], so the effective amount is B modulo WIDTH. SLT and SLTU produce an unsigned W bit result with either zero or one in bit 0. MIN and MAX return a complete operand.')
    operations = [
        ('00', 'ADD', 'A + B; C is carry out; V is signed overflow', '1'),
        ('01', 'SUB', 'A - B; C means no borrow; V is signed overflow', '1'),
        ('02', 'AND', 'A bitwise AND B', '1'), ('03', 'OR', 'A bitwise OR B', '1'),
        ('04', 'XOR', 'A bitwise XOR B', '1'), ('05', 'NOT', 'Bitwise complement of A; B ignored', '1'),
        ('06', 'SLL', 'Logical shift A left by the effective amount', '1'),
        ('07', 'SRL', 'Logical shift A right; fill with zero', '1'),
        ('08', 'SRA', 'Signed arithmetic shift A right; replicate sign', '1'),
        ('09', 'ROL', 'Rotate A left; zero amount returns A', '1'),
        ('0A', 'ROR', 'Rotate A right; zero amount returns A', '1'),
        ('0B', 'SLT', 'Signed A less than signed B', '1'),
        ('0C', 'SLTU', 'Unsigned A less than unsigned B', '1'),
        ('0D', 'MIN', 'Smaller signed operand; ties select B', '1'),
        ('0E', 'MAX', 'Larger signed operand; ties select A', '1'),
        ('0F', 'MUL', 'Low W bits of A times B; signedness does not affect low bits', 'W + 2'),
        ('10', 'MULH', 'High W bits of the signed 2W bit product', 'W + 2'),
        ('11', 'MULHU', 'High W bits of the unsigned 2W bit product', 'W + 2'),
        ('12', 'PASSB', 'Return B; A ignored', '1'),
        ('13 to 1F', 'Reserved', 'Return zero; illegal is one; NZCV is 0100', '1')]
    table(doc, ['Hex', 'Operation', 'Result definition', 'Latency'], operations, [0.65, 0.85, 4.35, 0.85], 9)
    paragraph(doc, 'Latency is the number of clock intervals from request acceptance to first response valid, not to response consumption. Backpressure does not change calculation latency; it postpones consumption.')

    new_page(doc, '4 Flags and numerical corner cases')
    table(doc, ['Flag', 'Bit', 'Definition'], [
        ('N', '3', 'Most significant bit of the returned W bit result'),
        ('Z', '2', 'One if every result bit is zero'),
        ('C', '1', 'ADD carry out; SUB no borrow; zero for every other operation'),
        ('V', '0', 'Signed ADD or SUB overflow; zero for every other operation')
    ], [0.65, 0.55, 5.5], 10)
    paragraph(doc, 'N and Z are derived from the returned slice, including high multiply results. The block does not report full product overflow or saturation. Comparisons, shifts, and rotates clear C and V rather than reporting shifted out bits.')
    heading(doc, 'Worked 32 bit examples', 2)
    table(doc, ['Operation', 'A', 'B', 'Result', 'NZCV'], [
        ('ADD', '7FFFFFFF', '00000001', '80000000', '1001'),
        ('ADD', 'FFFFFFFF', '00000001', '00000000', '0110'),
        ('SUB', '00000000', '00000001', 'FFFFFFFF', '1000'),
        ('SUB', '80000000', '00000001', '7FFFFFFF', '0011'),
        ('SLT', 'FFFFFFFF', '00000001', '00000001', '0000'),
        ('SLTU', 'FFFFFFFF', '00000001', '00000000', '0100'),
        ('MULH', 'FFFFFFFD', '00000007', 'FFFFFFFF', '1000'),
        ('MULHU', 'FFFFFFFD', '00000007', '00000006', '0000'),
        ('Reserved 1F', 'Any', 'Any', '00000000', '0100')
    ], [1.05, 1.45, 1.45, 1.45, 0.9], 9)
    heading(doc, 'Multiplier algorithm', 2)
    paragraph(doc, 'The multiplier uses a 2W bit accumulator and multiplicand, a W bit shifting multiplier, a counter, and a sign register. Each update conditionally adds the multiplicand when multiplier bit 0 is one, shifts the multiplicand left, and shifts the multiplier right. Exactly W updates occur for every multiply, including zero operands.')
    paragraph(doc, 'MULH converts signed operands to unsigned magnitudes, multiplies them, then conditionally applies a 2W bit two complement correction. The most negative operand is supported because its magnitude is representable as an unsigned W bit value. MUL and MULHU use unsigned multiplication; the low W product bits are identical for signed and unsigned arithmetic.')

    new_page(doc, '5 Controller state machine')
    picture(doc, 'state_diagram.png', 'Figure 2  Reset and flush have priority over all normal transitions. Unlabelled conditions retain the current state.')
    table(doc, ['State', 'Action', 'Next state condition'], [
        ('IDLE', 'Expose request ready; capture accepted payload', 'Accepted request goes to EXEC'),
        ('EXEC', 'Evaluate fast result or pulse multiply start', 'Multiply goes to MUL_WAIT; every other opcode goes to RESP'),
        ('MUL_WAIT', 'Wait for registered multiplier completion', 'multiply_done goes to RESP'),
        ('RESP', 'Expose held response payload', 'resp_ready_i goes to IDLE'),
        ('Any state', 'Cancel transaction and clear stored payload', 'Reset or flush returns to IDLE')
    ], [1.0, 2.65, 3.05], 9.5)
    paragraph(doc, 'The controller sees multiply_done one edge after the multiplier writes its final product. This registered boundary intentionally adds a cycle to the W iteration multiplier. The default case returns an invalid controller state to IDLE; it does not provide an SEU or fault containment guarantee.')

    new_page(doc, '6 Fast operation timing and stalls')
    paragraph(doc, 'Let E0 be the request acceptance edge. A fast operation captures its response at E1, so valid becomes high immediately after E1. The earliest response transfer is E2. With a continuously ready consumer, the next request can be accepted at E3: the minimum initiation interval is three clocks.')
    picture(doc, 'wave_add_stall.png', 'Figure 3  Simulated ADD of 7 and 5 returns 0000000C with tag 1. Three additional stalled response cycles are inserted before consumption.')
    table(doc, ['Edge', 'Post edge state', 'Observable behavior'], [
        ('E0', 'EXEC', 'Request captured; request ready falls; no valid response'),
        ('E1', 'RESP', 'Result 12, NZCV 0000 and tag 1 become valid'),
        ('E2 to E4', 'RESP', 'Consumer not ready; valid and payload remain unchanged'),
        ('E5', 'IDLE', 'Response consumed; request ready becomes high')
    ], [0.9, 1.45, 4.35], 9.5)
    paragraph(doc, 'The waveform shows post edge ready, while the Request accepted row records the pre edge handshake. Ready is therefore low in the acceptance sample even though it was high when the request was accepted. Invalid result intervals are shown as dashes.')

    new_page(doc, '7 Multiply timing')
    paragraph(doc, 'For a multiply accepted at E0, start is sampled by the multiplier at E1. Updates run from E2 through E(W+1). The multiplier registers its product and done at E(W+1); the controller captures the response at E(W+2). Earliest consumption is E(W+3), and the next request can be accepted at E(W+4).')
    picture(doc, 'wave_multiply.png', 'Figure 4  WIDTH 32 signed high multiply of minus 3 by 7 returns FFFFFFFF. Intermediate WAIT samples are omitted only for display.')
    table(doc, ['Width', 'First valid after acceptance', 'Earliest consumption', 'Minimum initiation interval'], [
        ('8', '10 clocks', '11 clocks', '12 clocks'), ('16', '18 clocks', '19 clocks', '20 clocks'),
        ('32', '34 clocks', '35 clocks', '36 clocks'), ('64', '66 clocks', '67 clocks', '68 clocks')
    ], [0.65, 2.1, 1.9, 2.05], 9.5)
    paragraph(doc, 'The request valid row remains high during this example because the testbench deliberately presents a second request while busy. Request ready stays low and no second request is accepted. Captured operands and the original tag remain in use.')
    paragraph(doc, 'Multiply latency is fixed by WIDTH and is independent of operand values. Response backpressure can extend total transaction occupancy without changing the product calculation interval.')

    new_page(doc, '8 Reset flush and illegal operations')
    picture(doc, 'wave_flush.png', 'Figure 5  Flush cancels an accepted multiply in MUL_WAIT. No response transfer occurs for the canceled tag.')
    heading(doc, 'Reset behavior', 2)
    paragraph(doc, 'Asserting rst_ni low clears the controller, operands, opcode, tag, response registers, accumulator, multiplier state, product, and completion pulse. Handshake outputs are masked during reset. Reset deassertion must be synchronized externally; normal request acceptance resumes when the unit is IDLE and flush is low.')
    heading(doc, 'Flush behavior', 2)
    paragraph(doc, 'At the next rising edge with flush_i high, the controller and multiplier return to empty state. Flush wins over request acceptance, multiply completion, and response consumption. A response blocked by backpressure can be discarded by flush. Downstream logic must use the same cancellation policy; it must not count a transfer while flush is asserted.')
    heading(doc, 'Illegal operation behavior', 2)
    paragraph(doc, 'Reserved opcodes still consume a request and return its tag. The response has zero result, NZCV 0100, and resp_illegal_o high. It follows the same one clock calculation latency and response stall behavior as a fast legal operation. No multiplier launch occurs.')

    new_page(doc, '9 RTL hierarchy and implementation details')
    table(doc, ['File', 'Instance or role', 'Logic type'], [
        ('alu_pkg.sv', 'Operation and flag constants', 'Package'),
        ('alu_top.sv', 'Controller and transaction registers', 'Sequential and combinational'),
        ('alu_datapath.sv', 'u_datapath result and flag selection', 'Combinational'),
        ('alu_arithmetic.sv', 'u_datapath.u_arithmetic shared add subtract', 'Combinational'),
        ('alu_logic.sv', 'u_datapath.u_logic bitwise functions', 'Combinational'),
        ('alu_compare.sv', 'u_datapath.u_compare signed unsigned compare', 'Combinational'),
        ('alu_shifter.sv', 'u_datapath.u_shifter shifts and rotations', 'Combinational'),
        ('alu_multiplier.sv', 'u_multiplier fixed iteration product', 'Sequential and combinational')
    ], [1.65, 3.2, 1.85], 9.5)
    heading(doc, 'RTL implementation rules', 2)
    paragraph(doc, 'Combinational blocks use always @* with complete assignments. Sequential blocks use always_ff and nonblocking assignments. default_nettype none prevents accidental implicit nets. Width and tag constraints are checked by simulation guards. No unsynthesizable delays, testbench tasks, or file operations occur in the RTL.')
    paragraph(doc, 'The arithmetic unit shares an adder by complementing B and adding one for subtraction. The multiplier avoids a combinational multiplication operator in synthesizable RTL and uses a 2W bit conditional adder instead. The shifter and comparator are separate hierarchy instances, making fanout, reconvergence, hierarchy boundaries, and sequential tracing visible.')
    heading(doc, 'Timing and physical implementation', 2)
    paragraph(doc, 'Potential critical paths include the W bit fast adder and result mux, variable shifts and rotations, and the 2W bit multiplier accumulator update. No frequency, area, or power target is claimed without a chosen technology library, constraints, and timing analysis. The block uses one clock and no generated clocks.')
    heading(doc, 'Tracing entry points', 2)
    paragraph(doc, 'Start at alu_top.req_a_i to inspect request capture, alu_top.operand_a_q for the registered datapath source, alu_top.u_datapath.u_arithmetic.result_o for arithmetic fanout, or alu_top.u_multiplier.accumulator_q for sequential multiply feedback. Forward and backward tracing should retain both combinational and sequential connections.')

    new_page(doc, '10 Verification evidence and requirements coverage')
    paragraph(doc, 'The self checking testbench compares each completed transaction against an independent operation model. It checks exact calculation latency, returned tag, NZCV, illegal status, backpressure stability, ignored busy requests, cancellation, and clean recovery. Random operands are reproducible using xorshift seed 0x6d2b79f5.')
    sims = [c for c in summary['checks'] if c['check'].startswith('sim_')]
    table(doc, ['WIDTH', 'Transactions', 'Cancellation cases', 'Simulation cycles', 'Status'],
          [(s['width'], s['transactions'], s['cancellations'], s['cycles'], 'PASS') for s in sims],
          [0.75, 1.4, 1.65, 1.65, 1.25], 9.5)
    paragraph(doc, 'Each width runs 224 directed transactions covering all 32 opcode encodings, 300 deterministic randomized transactions, and six recovery transactions. Six additional canceled transactions per width cover reset and flush during EXEC, MUL_WAIT, and a stalled RESP. The separate waveform demonstration checks three completions and one canceled multiply.')
    table(doc, ['Requirement', 'Evidence'], [
        ('R01  Every opcode has defined behavior', 'Seven corner operand pairs for all 32 encodings; reference_model'),
        ('R02  Arithmetic flags and wrapped results', 'Zero, all ones, signed extrema, carry and borrow cases'),
        ('R03  Signed and unsigned multiply', 'Signed extrema, random products and high slice comparison'),
        ('R04  Masked shifts and rotations', 'Amounts zero, WIDTH minus one, WIDTH and random values'),
        ('R05  Exact latency and one outstanding request', 'transact checks latency, busy and request ready'),
        ('R06  Stable response and preserved tag', 'Random stalls and changed request inputs while busy'),
        ('R07  Cancellation never creates a ghost response', 'cancel_transaction plus WIDTH plus 4 idle observation clocks'),
        ('R08  Synthesizable structural connectivity', 'Yosys hierarchy check, process conversion and check -assert at all widths')
    ], [2.55, 4.15], 9)
    paragraph(doc, 'The verification evidence is simulation and generic synthesis, not formal proof or exhaustive input coverage. Nondefault TAG_WIDTH values, CDC or RDC signoff, scan insertion, physical timing, and silicon fault analysis remain project integration responsibilities.')

    new_page(doc, '11 Reproduction and deliverable map')
    heading(doc, 'Run the functional and structural regression', 2)
    paragraph(doc, 'From the dynamic_rtl_trace project root, use the configured OSS CAD Suite tool path in data/input.json. An explicit --tool-bin option is available when the toolchain is elsewhere.')
    p = paragraph(doc, '.\\venv\\Scripts\\python.exe Design/test_designs/ALU/scripts/run_validation.py')
    for run in p.runs:
        run.font.name = 'Consolas'
        run.font.size = Pt(9)
    paragraph(doc, 'A successful run prints PASS for every supported width and every structural check. build/validation_summary.json records results, counts, seed and runtime. Logs retain exact command arguments. Each native subprocess has a 120 second watchdog.')
    table(doc, ['Location relative to ALU', 'Contents'], [
        ('rtl/', 'Eight SystemVerilog files plus compilation order in files.f'),
        ('tb/tb_alu.sv', 'Self checking testbench and timing demonstration mode'),
        ('scripts/run_validation.py', 'Reproducible compile simulate and structural check runner'),
        ('scripts/build_specification.py', 'Rebuild this document and diagram images from passing evidence'),
        ('build/validation_summary.json', 'Machine readable functional and structural evidence'),
        ('build/timing_demo.vcd', 'Full timing demonstration waveform for a waveform viewer'),
        ('build/timing_demo.csv', 'Post edge samples and pre edge handshake event markers'),
        ('docs/assets/', 'Block diagram state diagram and simulation derived waveform figures'),
        ('docs/ALU_Design_Specification.docx', 'This specification')
    ], [2.8, 3.9], 9.5)
    heading(doc, 'Compilation order and trace configuration', 2)
    paragraph(doc, 'Compile alu_pkg.sv before the seven modules. The package is not a module instance. For the tracing application, set rtl_workspace to Design/test_designs/ALU/rtl, top to alu_top, module to alu_top, signal_name to req_a_i, direction to forward, and bit_range to None. Generate a new netlist after editing RTL.')
    heading(doc, 'Review and release checks', 2)
    paragraph(doc, 'Review this interface contract, run the supplied regression on the release tool versions, inspect waveform cancellation and response stalls, and apply target specific synthesis and timing constraints. Record any opcode or latency changes in a new specification revision and update the executable reference model and expectations together.')
    output = DOCS / 'ALU_Design_Specification.docx'
    doc.save(output)
    print(output)
    print('Generated 12 planned pages with five figures from passing simulation evidence.')


if __name__ == '__main__':
    main()
