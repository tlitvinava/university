'''from flask import Flask, request, jsonify
from docx import Document
from difflib import get_close_matches
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# Читаем вопросы и ответы из файла
def load_docx(file_path):
    qa_dict = {}
    doc = Document(file_path)

    paragraphs = [para.text.strip() for para in doc.paragraphs if para.text.strip()]  # Убираем пустые строки

    i = 0
    while i < len(paragraphs):
        question = paragraphs[i]
        # Проверяем, чтобы вопрос начинался с заглавной буквы и не был пустым
        if question:
            answer_lines = paragraphs[i+1:i+3]  # Берем три строки после вопроса
            qa_dict[question] = " ".join(answer_lines)  # Объединяем в один ответ
            i += len(answer_lines)  # Пропускаем строки ответа
        i += 1

    return qa_dict


qa_dict = load_docx("C:\\Users\\HP\\Desktop\\clone\\cheat\\UltraMegaSuperDuperVoprosy_maximalnaya_polnaya_uber_versia_dlya.docx")

@app.route('/get_answer', methods=['POST'])
def get_answer():
    data = request.json
    question = data['question']
    matches = get_close_matches(question, qa_dict.keys(), n=1, cutoff=0.7)
    answer = qa_dict[matches[0]] if matches else "Ответ не найден"
    return jsonify({"answer": answer})

if __name__ == "__main__":
    app.run(port=5000)
'''



import re
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

def load_txt(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def clean_text(text):
    text = text.replace('\u00A0', ' ')
    text = text.replace('&nbsp;', ' ')
    text = re.sub(r'[^\S\r\n]+', ' ', text)
    text = re.sub(r'[\x00-\x08\x0B-\x1F\x7F]', '', text)
    return text.strip()

def extract_answer_from_block(question, full_text):
    question = clean_text(question)
    question_match = re.search(re.escape(question), full_text, re.IGNORECASE)
    
    if not question_match:
        return "Ответ не найден"

    question_start = question_match.start()
    text_after_question = full_text[question_start + len(question):]

    # Проверяем, есть ли сразу \n после вопроса
    if text_after_question.startswith("\n"):
        lines_after_question = text_after_question.split("\n")
        answer = ""
        for line in lines_after_question[1:]:  # Пропускаем первую строку, она пустая из-за \n
            if re.match(r'^[\t ]*(Вопрос|Книга|Раздел)', line, re.IGNORECASE):
                break
            answer += line + "\n"
        answer = answer.strip()
    else:
        # Берем текст до следующего "Вопрос", "Книга", "Раздел" или 100 символов
        next_question_match = re.search(r'(Вопрос|Книга|Раздел)', text_after_question, re.IGNORECASE)
        if next_question_match:
            answer = text_after_question[:next_question_match.start()].strip()
        else:
            answer = text_after_question[:100].strip()

    return answer

full_text = clean_text(load_txt("UltraMegaSuperDuperVoprosy_maximalnaya_polnaya_uber_versia_dlya (1).txt"))

@app.route('/get_answer', methods=['POST'])
def get_answer():

    data = request.json
    question = data['question']
    is_image = data.get('is_image', False)

    if is_image:
        question = question.replace('\r\n', ' ')

    print(question)
    print(is_image)
    answer = extract_answer_from_block(question, full_text)
    return jsonify({"answer": answer})

if __name__ == "__main__":
    app.run(port=5000)
