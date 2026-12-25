from __future__ import annotations
import xml.etree.ElementTree as ET
from .book_model import ContentNode


def validate_xml_depth(root: ET.Element, max_depth: int = 256) -> None:
    """Bound nesting before recursive conversion of an XML tree."""
    stack = [iter(root)]
    while stack:
        child = next(stack[-1], None)
        if child is None:
            stack.pop()
        else:
            if len(stack) >= max_depth:
                raise ValueError(f"XML nesting exceeds the {max_depth}-level safety limit.")
            stack.append(iter(child))

def from_element(el: ET.Element) -> ContentNode:
    return ContentNode(tag=el.tag, text=el.text, tail=el.tail,
                      attributes=dict(el.attrib), children=[from_element(c) for c in list(el)])

def to_element(node: ContentNode) -> ET.Element:
    el = ET.Element(node.tag, node.attributes)
    el.text, el.tail = node.text, node.tail
    for child in node.children:
        el.append(to_element(child))
    return el

def local_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1]
