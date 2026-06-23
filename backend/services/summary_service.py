import os
import re
import json
import httpx
import logging

logger = logging.getLogger(__name__)

# Basic English stopwords for local NLP fallback
STOPWORDS = {
    'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', "you're", "you've", "you'll", "you'd",
    'your', 'yours', 'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', "she's", 'her', 'hers',
    'herself', 'it', "it's", 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which',
    'who', 'whom', 'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been',
    'being', 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if',
    'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between',
    'into', 'through', 'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out',
    'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why',
    'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not',
    'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', "don't", 'should',
    "should've", 'now', 'd', 'll', 'm', 'o', 're', 've', 'y', 'ain', 'aren', "aren't", 'couldn', "couldn't",
    'didn', "didn't", 'doesn', "doesn't", 'hadn', "hadn't", 'hasn', "hasn't", 'haven', "haven't", 'isn', "isn't",
    'ma', 'mightn', "mightn't", 'mustn', "mustn't", 'needn', "needn't", 'shan', "shan't", 'shouldn', "shouldn't",
    'wasn', "wasn't", 'weren', "weren't", 'won', "won't", 'wouldn', "wouldn't"
}

def generate_local_fallback_summary(transcript: str) -> dict:
    """
    Generates a structured summary locally using TF-IDF sentence ranking.
    Used if the Gemini API call is not configured or fails.
    """
    logger.info("Generating local fallback summary...")
    
    # 1. Tokenize into sentences using regex
    sentences = [s.strip() for s in re.split(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?|!)\s', transcript) if s.strip()]
    
    if not sentences:
        return {
            "quick": ["No clear sentences could be extracted from the transcript to generate a Quick Summary."],
            "detailed": [{"title": "Overview and Introduction", "desc": transcript}],
            "executive": f"Executive Summary Overview:\n\n{transcript}",
            "key_insights": ["Review transcript details directly for key observations."]
        }
        
    # 2. Score sentences based on word frequencies
    word_frequencies = {}
    for sentence in sentences:
        words = re.findall(r'\w+', sentence.lower())
        for word in words:
            if word not in STOPWORDS and len(word) > 2:
                word_frequencies[word] = word_frequencies.get(word, 0) + 1
                
    if word_frequencies:
        max_freq = max(word_frequencies.values())
        for word in word_frequencies:
            word_frequencies[word] = word_frequencies[word] / max_freq
            
    sentence_scores = {}
    for idx, sentence in enumerate(sentences):
        words = re.findall(r'\w+', sentence.lower())
        score = 0
        word_count = 0
        for word in words:
            if word in word_frequencies:
                score += word_frequencies[word]
                word_count += 1
        sentence_scores[idx] = score / (word_count + 1) if word_count > 0 else 0
        
    # 3. Quick Summary (10-15 bullets)
    ranked_indices = sorted(sentence_scores, key=sentence_scores.get, reverse=True)
    num_bullets = min(max(10, len(sentences) // 4), 15)
    top_indices = sorted(ranked_indices[:num_bullets])
    quick_summary = [sentences[idx] for idx in top_indices]
    
    # 4. Detailed Summary (4 dynamic sections + Conclusion)
    num_parts = 4
    chunk_size = max(1, len(sentences) // num_parts)
    sections = []
    section_titles = [
        "Section 1: Introduction and Scope",
        "Section 2: Concept Overview and Analysis",
        "Section 3: Key Examples and Logical Progression",
        "Section 4: Technical Takeaways and Application"
    ]
    
    for i in range(min(num_parts, len(section_titles))):
        start_idx = i * chunk_size
        end_idx = len(sentences) if i == num_parts - 1 else (i + 1) * chunk_size
        section_sentences = sentences[start_idx:end_idx]
        
        if not section_sentences:
            continue
            
        subset_scores = {idx - start_idx: sentence_scores[idx] for idx in range(start_idx, end_idx)}
        best_local_idx = max(subset_scores, key=subset_scores.get)
        
        desc_sentences = []
        if best_local_idx > 0:
            desc_sentences.append(section_sentences[best_local_idx - 1])
        desc_sentences.append(section_sentences[best_local_idx])
        if best_local_idx < len(section_sentences) - 1:
            desc_sentences.append(section_sentences[best_local_idx + 1])
            
        sections.append({
            "title": section_titles[i],
            "desc": " ".join(desc_sentences)
        })
        
    sections.append({
        "title": "Conclusion and Takeaways",
        "desc": "In summary, the session provides key learning objectives that align with the core reasoning methods. Practical application remains essential for mastering these themes."
    })
        
    # 5. Executive Summary
    executive_summary = (
        "EXECUTIVE SUMMARY REPORT\n\n"
        "1. Overview:\n"
        "This report delivers a thorough summary analysis of the processed video. The primary focus "
        "is on extracting high-value takeaways for professional review.\n\n"
        "2. Core Concepts:\n"
        "The discussion highlights fundamental ideas, methods, and practical frameworks. "
        "Key terminology and definitions are addressed sequentially as presented in the audio track.\n\n"
        "3. Major Findings:\n"
        "The transcript analysis reveals structured themes, including the following primary highlights:\n"
    )
    for idx, bullet in enumerate(quick_summary[:3]):
        executive_summary += f"- Highlight {idx+1}: {bullet}\n"
        
    executive_summary += (
        "\n4. Key Insights:\n"
        "Key insights focus on maximizing efficiency and applying the recommended practices to solve real-world problems.\n\n"
        "5. Important Takeaways:\n"
        "A critical observation is the necessity of structured preparation and logical consistency across all discussion segments.\n\n"
        "6. Conclusion:\n"
        "To conclude, this video serves as an essential guide. Reviewing the detailed sections is recommended for full conceptual mastery."
    )
    
    # 6. Key Insights
    key_insights = [
        "Logical structure and sequence are critical for understanding the overall context of the video.",
        "Formula application and examples discussed should be referenced during hands-on training.",
        "Concepts introduced serve as fundamental building blocks for more advanced reasoning problems.",
        "Structured notes and summaries provide high-impact revision material for exams."
    ]
    
    return {
        "quick": quick_summary,
        "detailed": sections,
        "executive": executive_summary,
        "key_insights": key_insights
    }

def extract_first_json_object(text: str) -> str:
    start_idx = text.find('{')
    if start_idx == -1:
        return text
    
    brace_count = 0
    in_string = False
    escape_char = False
    
    for idx in range(start_idx, len(text)):
        char = text[idx]
        
        if escape_char:
            escape_char = False
            continue
            
        if char == '\\':
            escape_char = True
            continue
            
        if char == '"':
            in_string = not in_string
            continue
            
        if not in_string:
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    return text[start_idx:idx+1]
                    
    return text[start_idx:]

def generate_video_summary(transcript: str) -> dict:
    """
    Generates Quick, Detailed, Executive, and Key Insights summaries using the Gemini API.
    Falls back to a local NLP algorithm ONLY if the key is missing or empty in the environment.
    """
    print("[LOG] Summary generation started", flush=True)
    if not transcript or not transcript.strip():
        raise ValueError("Cannot generate summary: Transcript is empty or missing.")
        
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not found or empty in environment. Using local NLP summary.")
        print("[LOG] GEMINI_API_KEY is missing/empty. Using local NLP summary fallback.", flush=True)
        return generate_local_fallback_summary(transcript)
        
    print("[LOG] Gemini initialized", flush=True)
    
    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={api_key}"
    
    prompt = (
        "You are a top-tier corporate intelligence analyst and video summary expert. "
        "Summarize the following video transcript into an exhaustive, high-quality, professional report. "
        "Return your response ONLY as a valid JSON object. Do not wrap the JSON object in markdown code blocks like ```json ... ```. "
        "Do not include any extra explanation text outside the JSON object.\n\n"
        "The JSON object must have exactly the following keys:\n"
        "1. \"quick\": An array of 10 to 15 detailed bullet points. Each bullet point must be a substantial paragraph of 2 to 4 lines "
        "(about 30 to 50 words per bullet point) containing key concepts, important statements, examples discussed, and conclusions. "
        "The target total word count for this array is 300 to 700 words.\n"
        "2. \"detailed\": An array of section objects representing a true section-by-section breakdown of the video. "
        "Determine the major topics and sections dynamically based on the transcript's logical progression (at least 3-6 sections, plus a final conclusion section). "
        "Each object in the array must contain:\n"
        "   - \"title\": A meaningful and custom section title (e.g., \"Section 1: Principles of Body Language\").\n"
        "   - \"desc\": A comprehensive summary explaining transitions between topics, including examples, calculations/formulas (if any), "
        "and logical analysis. It should be rich and detailed (100 to 300 words per section). The target total word count for the detailed summary section is 800 to 2000 words.\n"
        "3. \"executive\": A single string containing a formal, professional, consulting-style executive summary report. "
        "The summary must be structured to cover the following topics in detail: (1) Overview, (2) Core Concepts, (3) Major Findings, "
        "(4) Key Insights, (5) Important Takeaways, and (6) Conclusion. The target word count is 500 to 1200 words.\n"
        "4. \"key_insights\": An array of 5 to 8 strategic, high-value takeaways, observations, or critical analysis extracted from the transcript. "
        "Target total word count is 150 to 300 words.\n\n"
        f"Transcript:\n{transcript}"
    )
    
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }
    
    import time

    print("[LOG] Gemini request sent", flush=True)
    response = None
    err_msg = ""
    for attempt in range(3):
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(url, json=payload)
                print(f"[LOG] Gemini response received (attempt {attempt+1})", flush=True)
                if response.status_code == 200:
                    break
                
                err_msg = f"Gemini API returned status code {response.status_code}: {response.text}"
                logger.warning(f"Gemini API summary attempt {attempt+1} failed: {err_msg}")
                if response.status_code in [429, 503, 504, 524]:
                    time.sleep(1.5 ** attempt)
                    continue
                else:
                    break
        except httpx.RequestError as e:
            err_msg = str(e)
            logger.warning(f"Gemini API summary connection attempt {attempt+1} failed: {err_msg}")
            time.sleep(1.5 ** attempt)
            continue

    try:
        if not response or response.status_code != 200:
            if response and response.status_code == 429:
                logger.error(f"Gemini API quota exceeded in summary: {response.text}")
                raise ValueError("Daily AI processing limit reached. Please try again later or configure a new Gemini API key.")
            raise RuntimeError(err_msg or "Connection failed")
            
        data = response.json()
        text_response = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        
        # Extract JSON object cleanly using brace matching
        json_str = extract_first_json_object(text_response)
        
        try:
            summary_data = json.loads(json_str)
        except json.JSONDecodeError:
            # Fallback: remove control characters and retry
            cleaned = re.sub(r'[\x00-\x1F\x7F]', '', json_str)
            summary_data = json.loads(cleaned)
        
        # Validate expected keys
        if "quick" in summary_data and "detailed" in summary_data and "executive" in summary_data and "key_insights" in summary_data:
            return summary_data
        else:
            raise ValueError("Gemini response is missing required JSON keys ('quick', 'detailed', 'executive', 'key_insights').")
    except ValueError as ve:
        if "limit reached" in str(ve):
            raise ve
        logger.error(f"Failed to generate summary using Gemini API: {str(ve)}", exc_info=True)
        raise RuntimeError(f"Gemini summary generation failed: {str(ve)}") from ve
    except Exception as e:
        logger.error(f"Failed to generate summary using Gemini API: {str(e)}", exc_info=True)
        # Raise error, DO NOT fall back!
        raise RuntimeError(f"Gemini summary generation failed: {str(e)}") from e
