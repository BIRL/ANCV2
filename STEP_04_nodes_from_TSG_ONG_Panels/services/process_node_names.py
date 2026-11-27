from typing import List
import re


def is_valid_node(name: str) -> bool:
    """
    Check if a node name is valid according to the rules.
    
    Args:
        name (str): Node name to validate
        
    Returns:
        bool: True if node name is valid, False otherwise
    """
    # Skip if empty after stripping
    if not name or not name.strip():
        return False
        
    # Skip if starts or ends with dash
    if name.strip().startswith('-') or name.strip().endswith('-'):
        return False
        
    # Skip if single character (except special cases like gene names)
    if len(name.strip()) == 1:
        return False
        
    # Skip if purely numeric (including semicolons)
    # First remove semicolons and any spaces
    cleaned = name.replace(';', '').replace(' ', '')
    if cleaned.replace('.', '').isdigit():  # Also handle decimal points
        return False
        
    return True


def extract_nodes_from_brackets(text: str) -> List[str]:
    """
    Extract node names from text containing square or round brackets.
    
    Args:
        text (str): Text containing bracketed content
        
    Returns:
        List[str]: List of extracted node names
    """
    nodes = []
    
    # Extract content from square brackets
    square_bracket_pattern = r'\[(.*?)\]'
    square_matches = re.findall(square_bracket_pattern, text)
    
    # Extract content from round brackets
    round_bracket_pattern = r'\((.*?)\)'
    round_matches = re.findall(round_bracket_pattern, text)
    
    # Process matches from both types of brackets
    for match in square_matches + round_matches:
        # Split by comma if present
        parts = [p.strip() for p in match.split(',')]
        for part in parts:
            # Handle cases like "SEC63 (6q21)"
            sub_parts = re.split(r'\s*[\(\)]\s*', part)
            nodes.extend(sub_parts)
    
    # Also add the text outside brackets
    # Remove all bracket content first
    clean_text = re.sub(r'\[.*?\]', '', text)
    clean_text = re.sub(r'\(.*?\)', '', clean_text)
    nodes.extend(clean_text.split())
    
    return nodes


def process_node_name(node_name: str) -> List[str]:
    """
    Process node names according to the specified rules.
    
    Handles:
    - Brackets: "6q- [SEC63 (6q21), MYB (6q23)]" -> ["SEC63", "MYB", "6q21", "6q23"]
    - Slashes: "CCND1/IgH" -> ["CCND1", "IgH"]
    - Semicolons: "t(11;14)" -> ["11", "14"] (which will be filtered out as numeric)
    - Commas: "HLA-DP, DR, DQ, DX Antigen" -> ["HLA-DP", "DR", "DQ", "DX Antigen"]
    
    Args:
        node_name (str): The node name to process
        
    Returns:
        List[str]: List of valid node names
    """
    if not isinstance(node_name, str):
        return [str(node_name)] if is_valid_node(str(node_name)) else []
    
    nodes = []
    
    # First handle forward slashes - split the text by / and process each part separately
    parts = node_name.split('/')
    for part in parts:
        # Process brackets in each part
        bracket_nodes = extract_nodes_from_brackets(part.strip())
        nodes.extend(bracket_nodes)
        
        # Process the main text of each part (removing brackets first)
        clean_text = re.sub(r'\[.*?\]', '', part)
        clean_text = re.sub(r'\(.*?\)', '', clean_text)
        
        # Split by remaining delimiters (comma and semicolon)
        for subpart in re.split(r'[,;]', clean_text):
            # Handle multi-word parts (like "DX Antigen")
            sub_parts = subpart.strip().split()
            nodes.extend(sub_parts)
    
    # Clean and validate nodes
    valid_nodes = []
    for node in nodes:
        node = node.strip()
        if is_valid_node(node):
            valid_nodes.append(node)
    
    return list(set(valid_nodes))  # Remove duplicates 