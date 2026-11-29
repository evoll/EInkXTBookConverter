from __future__ import annotations
import xml.etree.ElementTree as ET
from .book_model import ContentNode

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
