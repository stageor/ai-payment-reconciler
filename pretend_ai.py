import csv
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# pretend ai for crash test and speed test. it knows right answers, waits a little and costs nothing.
# start: python pretend_ai.py 11999 0.5

port = int(sys.argv[1])
seconds = float(sys.argv[2])
questions = 0


def read_answers():
    with open("data/practice_answers.json") as answers_file:
        right_answers = json.load(answers_file)
    answers = {}
    with open("data/practice_payments.csv") as payments_file:
        for payment in csv.DictReader(payments_file):
            for right_answer in right_answers:
                if right_answer["payment_number"] == payment["payment_number"]:
                    orders = ", ".join(str(order_number) for order_number in right_answer["orders"])
                    # same words as in question
                    clue = "payer: " + payment["payer"] + "\namount: " + payment["amount"] + " euro\nnote: " + payment["note"] + "\n"
                    answers[clue] = "reason: same name\norders: " + orders + "\nproblem: " + right_answer["problem"]
    return answers


answers = read_answers()


class PretendAi(BaseHTTPRequestHandler):
    def log_message(self, *words):
        pass

    def send(self, data):
        text = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(text)))
        self.end_headers()
        try:
            self.wfile.write(text)
        except (BrokenPipeError, ConnectionResetError):
            # worker was stopped while it waited, this is what crash test does
            pass

    # says how many questions came
    def do_GET(self):
        self.send({"questions": questions})

    def do_POST(self):
        global questions
        questions = questions + 1
        question = json.loads(self.rfile.read(int(self.headers["content-length"])))["messages"][0]["content"]
        time.sleep(seconds)
        answer_text = "problem: not sure"
        for clue in answers:
            if clue in question:
                answer_text = answers[clue]
        self.send({
            "id": "1", "object": "chat.completion", "created": 1, "model": "pretend",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": answer_text}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        })


ThreadingHTTPServer(("127.0.0.1", port), PretendAi).serve_forever()
