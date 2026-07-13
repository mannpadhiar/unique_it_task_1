import fitz
import re
from google import genai
import os

doc = fitz.open("Modern Refrigeration and Air Conditioning.pdf")

chapters = []

#find chapter start pages
for page_no in range(len(doc)):
    text = doc[page_no].get_text()

    if re.search(r"CHAPTER\s+\d+", text) and "Chapter Outline" in text:
        match = re.search(r"CHAPTER\s+(\d+)", text)

        chapter_no = int(match.group(1))

        chapters.append({
            "chapter": chapter_no,
            "start_page": page_no
        })

#calculate end pages
for i in range(len(chapters)):

    if i == len(chapters)-1:
        end = len(doc)-1
    else:
        end = chapters[i+1]["start_page"]-1

    chapters[i]["end_page"] = end

#extract chapter content
for chapter in chapters:

    content = []

    for page in range(chapter["start_page"], chapter["end_page"]+1):
        content.append(doc[page].get_text())

    chapter["content"] = "\n".join(content)

# extract Review Questions
for chapter in chapters:

    match = re.search(
        r"Review Questions(.*?)(Appendix Contents|\Z)",
        chapter["content"],
        re.S
    )

    if match:
        review_questions = match.group(1)

        review_questions = re.sub(r'Copyright.*?2017', '', review_questions)
        review_questions = re.sub(r'Chapter\s+\d+.*?\d+', '', review_questions)
        review_questions = re.sub(r'\n\s*\d+\s*\n', '\n', review_questions)

        pattern = r'^\s*\d+\..*?(?=^\s*\d+\.|\Z)'

        questions = re.findall(
            pattern,
            review_questions,
            re.S | re.M
        )

        mcqs = []

        #parse every question
        for q in questions:

            question_match = re.search(
                r'^\s*(\d+)\.\s*(.*?)\nA\.',
                q,
                re.S
            )

            if not question_match:
                continue

            question_number = int(question_match.group(1))

            question = question_match.group(2).strip()

            options = {}

            option_matches = re.findall(
                r'([A-D])\.\s*(.*?)(?=\n[A-D]\.|\Z)',
                q,
                re.S
            )

            for key, value in option_matches:

                value = value.replace("\n", " ").strip()

                options[key] = value

            mcqs.append({
                "number": question_number,
                "question": question,
                "options": options
            })

        chapter["mcqs"] = mcqs


chapter = chapters[0]
chapter_content = chapter["content"]
example_mcqs = chapter["mcqs"]

prompt = f"""
        You are an expert HVAC exam setter.
        Below is the study material for one chapter.
        CHAPTER CONTENT

        {chapter_content}

        EXAMPLE MCQs

        {example_mcqs}

        Generate 20 NEW MCQs.

        Requirements:
        - Don't copy existing questions.
        - Cover different concepts from the chapter.
        - Same difficulty.
        - Give Four options.
        - Exactly one correct answer.
        - Include the correct answer.
        - Include a short explanation.

        Return JSON only.
        Format:
        [
        {{
        "question":"",
        "options": {{
            "A":"",
            "B":"",
            "C":"",
            "D":""
        }},
        "answer":"B",
        "explanation":"..."
        }}
        ]
    """

API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY)

response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents=prompt
)

print(response.text)


