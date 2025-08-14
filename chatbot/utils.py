import re

def contains_html_tags(text):
    # Regular expression pattern to match HTML tags
    pattern = re.compile(r'<.*?>')
    # Search for HTML tags in the text
    return bool(pattern.search(text))