from lxml import etree
from typing import Optional, List, Dict, Any

def parse_xml(xml_content: str) -> Optional[etree._Element]:
    """
    Parses an XML string and returns the root element.
    """
    try:
        return etree.fromstring(xml_content)
    except etree.XMLSyntaxError as e:
        # logger.error(f"XML parsing error: {e}")
        return None

def find_elements_by_tag(root: etree._Element, tag: str) -> List[etree._Element]:
    """
    Finds all elements with a given tag.
    """
    return root.findall(f".//{tag}")

def get_element_text(element: etree._Element) -> Optional[str]:
    """
    Gets the text content of an XML element.
    """
    return element.text.strip() if element.text else None

def get_element_attribute(element: etree._Element, attribute: str) -> Optional[str]:
    """
    Gets the value of a specific attribute from an XML element.
    """
    return element.get(attribute)

def xml_to_dict(element: etree._Element) -> Dict[str, Any]:
    """
    Converts an XML element and its children into a dictionary.
    """
    result = {element.tag: {} if element.attrib else None}
    if element.attrib:
        result[element.tag].update(element.attrib)
    if element.text and element.text.strip():
        result[element.tag]['_text'] = element.text.strip()

    for child in element:
        child_dict = xml_to_dict(child)
        if child.tag in result[element.tag]:
            if not isinstance(result[element.tag][child.tag], list):
                result[element.tag][child.tag] = [result[element.tag][child.tag]]
            result[element.tag][child.tag].append(child_dict[child.tag])
        else:
            result[element.tag].update(child_dict)
    return result
