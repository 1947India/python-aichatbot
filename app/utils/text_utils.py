import re
from typing import List

def clean_text(text: str) -> str:
    """
    Cleans text by removing extra whitespace and special characters.
    """
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_keywords(text: str, num_keywords: int = 5) -> List[str]:
    """
    Extracts keywords from text (placeholder for more advanced NLP).
    """
    # This is a very basic keyword extraction. In a real scenario,
    # you'd use a more sophisticated NLP library (e.g., spaCy, NLTK, RAKE).
    words = [word.lower() for word in re.findall(r'\b\w+\b', text) if len(word) > 2]
    word_counts = {}
    for word in words:
        word_counts[word] = word_counts.get(word, 0) + 1

    sorted_keywords = sorted(word_counts.items(), key=lambda item: item[1], reverse=True)
    return [keyword for keyword, count in sorted_keywords[:num_keywords]]

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Splits text into smaller chunks with optional overlap.
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += (chunk_size - overlap)
        if start + chunk_size > len(text) and start < len(text):
            chunks.append(text[start:])
            break
    return list(dict.fromkeys(chunks)) # Remove duplicates if any
