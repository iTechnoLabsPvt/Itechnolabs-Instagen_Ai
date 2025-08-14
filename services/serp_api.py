import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import serpapi
from stealth_ai.settings import SERP_API_KEY


def perform_google_search(query, num_results=5):
    """
    Perform a Google search using SerpApi and return top titles, links, and snippets in HTML format.

    Args:
    - query (str): The search query.
    - num_results (int): The number of top results to return. Default is 5.

    Returns:
    - str: HTML formatted string containing top titles, links, and snippets.
    """
    client = serpapi.Client(api_key=SERP_API_KEY)
    results = client.search({
        'engine': 'google',
        'q': query,
    })

    # Extract the specified number of titles, links, and snippets from the search results
    top_results = []

    for idx, result in enumerate(results.get('organic_results', [])[:int(num_results)], 0):
        title = result.get('title', '')
        link = result.get('link', '')
        snippet = result.get('snippet', '')
        top_results.append(f"""
                <span>{idx + 1}. <a href="{link}" target="_blank">{title}</a></span>
                <p>{snippet}</p>
        """)

    # Format the top results as a single HTML string
    formatted_results = "".join(top_results)
    
    return formatted_results

