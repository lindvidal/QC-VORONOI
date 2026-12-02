# OOXML Native Track Changes & Three-Line Tables Reference

Technical XML recipes for [SKILL.md](../SKILL.md) implementing Anthropic's OOXML patterns in pure Python (`python-docx` / `xml.etree.ElementTree`).

---

## 1. Native Word Track Changes (`<w:ins>` and `<w:del>`)

Word's native revision tracking inside `word/document.xml` uses namespace `xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"`:

- **Insertion (`<w:ins>`):** Uses standard `<w:t xml:space="preserve">`:
  ```xml
  <w:ins w:id="101" w:author="Lindemberg Vidal" w:date="2026-11-27T00:00:00Z">
    <w:r>
      <w:t xml:space="preserve">inserted scientific text</w:t>
    </w:r>
  </w:ins>
  ```
- **Deletion (`<w:del>`):** **CRITICAL:** Inside `<w:del>`, text MUST use `<w:delText>` (NOT `<w:t>`), otherwise Word displays deleted text as normal text:
  ```xml
  <w:del w:id="102" w:author="Lindemberg Vidal" w:date="2026-11-27T00:00:00Z">
    <w:r>
      <w:delText xml:space="preserve">removed baseline text</w:delText>
    </w:r>
  </w:del>
  ```
- **Unique `w:id` Rule:** Every `<w:ins>`, `<w:del>`, `<w:commentRangeStart>`, and `<w:bookmarkStart>` across `word/document.xml` must carry a **unique integer `w:id`**. Start new revision IDs above `max(existing_ids) + 1`.

---

## 2. Python Helper to Append Tracked Runs in `python-docx`

```python
from datetime import datetime, timezone
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def append_tracked_change(paragraph, text: str, kind: str, rev_id: int, author: str = "Lindemberg Vidal"):
    """Append a native Word <w:ins> or <w:del> run to a python-docx paragraph."""
    assert kind in ("ins", "del")
    tag = "w:ins" if kind == "ins" else "w:del"
    text_tag = "w:t" if kind == "ins" else "w:delText"

    rev_el = OxmlElement(tag)
    rev_el.set(qn("w:id"), str(rev_id))
    rev_el.set(qn("w:author"), author)
    rev_el.set(qn("w:date"), datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    run_el = OxmlElement("w:r")
    t_el = OxmlElement(text_tag)
    t_el.set(qn("xml:space"), "preserve")
    t_el.text = text
    run_el.append(t_el)
    rev_el.append(run_el)
    paragraph._p.append(rev_el)
```

---

## 3. Repeating Table Header & Three-Line Borders (`python-docx`)

```python
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls


def set_repeat_table_header(row):
    """Ensure header row repeats across page breaks in Word."""
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def set_booktabs_table_borders(table):
    """Apply clean Elsevier three-line horizontal borders (no vertical lines)."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f"""
        <w:tblBorders {nsdecls("w")}>
          <w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>
          <w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>
          <w:insideH w:val="none"/>
          <w:left w:val="none"/>
          <w:right w:val="none"/>
          <w:insideV w:val="none"/>
        </w:tblBorders>
        """
    )
    tblPr.append(borders)
```
