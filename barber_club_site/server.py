"""Servidor HTTP da Barber Club.

Este módulo serve o front-end estático e expõe a rota de cadastro de usuários.
A lógica central fica em um handler HTTP simples, com banco SQLite para persistência.
"""

import hashlib
import json
import os
import re
import secrets
import sqlite3
from contextlib import closing
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


# Diretório base do projeto e configurações do servidor.
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.environ.get("BARBER_DB_PATH", BASE_DIR / "data" / "barber_club.db")
)
HOST = os.environ.get("BARBER_HOST", "127.0.0.1")
PORT = int(os.environ.get("BARBER_PORT", "8000"))
MAX_REQUEST_SIZE = 16_384
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# Cria as tabelas necessárias no banco SQLite, caso ainda não existam.
def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


# Handler principal do servidor: serve arquivos estáticos e responde à API.
class BarberClubHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Define a pasta raiz do projeto para servir páginas e assets.
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    # Envia resposta JSON padronizada com status e payload.
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # Processa requisições POST para cadastro de usuário.
    def do_POST(self):
        # Restringe a rota para a API de cadastro.
        if urlsplit(self.path).path != "/api/signup":
            self.send_json(404, {"error": "Rota não encontrada."})
            return

        # Valida o tamanho e o corpo da requisição antes de processar.
        content_length = self.headers.get("Content-Length")
        try:
            request_size = int(content_length)
        except (TypeError, ValueError):
            self.send_json(400, {"error": "Tamanho da requisição inválido."})
            return

        if request_size > MAX_REQUEST_SIZE:
            self.send_json(413, {"error": "Requisição muito grande."})
            return

        try:
            payload = json.loads(self.rfile.read(request_size))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "Envie os dados em formato JSON válido."})
            return

        if not isinstance(payload, dict):
            self.send_json(400, {"error": "Dados de cadastro inválidos."})
            return

        name = payload.get("name")
        email = payload.get("email")
        password = payload.get("password")

        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
            self.send_json(400, {"error": "Informe um nome com até 100 caracteres."})
            return
        if any(ord(character) < 32 for character in name):
            self.send_json(400, {"error": "O nome informado contém caracteres inválidos."})
            return
        if not isinstance(email, str) or len(email) > 254:
            self.send_json(400, {"error": "Informe um e-mail válido."})
            return
        email = email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(email):
            self.send_json(400, {"error": "Informe um e-mail válido."})
            return
        if not isinstance(password, str) or not 8 <= len(password) <= 128:
            self.send_json(400, {"error": "A senha deve ter entre 8 e 128 caracteres."})
            return

        # Gera hash seguro com scrypt e um salt aleatório para proteger a senha.
        salt = secrets.token_bytes(16)
        password_hash = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=16_384, r=8, p=1
        )
        stored_hash = f"scrypt$16384${salt.hex()}${password_hash.hex()}"

        try:
            # Salva o usuário com nome normalizado e e-mail em minúsculas.
            with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
                cursor = connection.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name.strip(), email, stored_hash),
                )
                user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            self.send_json(409, {"error": "Já existe uma conta com este e-mail."})
            return
        except sqlite3.Error:
            self.log_error("Falha ao salvar o cadastro no banco de dados.")
            self.send_json(500, {"error": "Não foi possível salvar o cadastro."})
            return

        self.send_json(
            201,
            {
                "message": "Cadastro realizado com sucesso.",
                "user": {"id": user_id, "name": name.strip(), "email": email},
            },
        )


# Inicializa o banco e inicia o servidor HTTP em background.
def main():
    initialize_database()
    server = ThreadingHTTPServer((HOST, PORT), BarberClubHandler)
    print(f"Barber Club disponível em http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
