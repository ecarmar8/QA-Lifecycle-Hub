from html.parser import HTMLParser


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_endtag(self, tag):
        if tag in {"p", "div", "li"}:
            self.parts.append("\n")

    def handle_starttag(self, tag, attrs):
        if tag == "br":
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def adf_text(value):
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        return ""
    kind = value.get("type")
    if kind == "text":
        return value.get("text", "")
    if kind == "hardBreak":
        return "\n"
    text = "".join(adf_text(node) for node in value.get("content", []))
    return text + "\n" if kind in {"paragraph", "heading", "listItem"} else text


def criteria_lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def html_text(value):
    parser = PlainText()
    parser.feed(value or "")
    parser.close()
    return "".join(parser.parts).strip()
