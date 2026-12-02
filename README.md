# Python Quest

App de aprendizado de Python (Expo + React Native) com backend local em **Python (Flask) + SQLite**.
Nenhum serviço de nuvem é usado: contas, perfis, XP e sessões ficam no arquivo `database.db`, criado
automaticamente na raiz do projeto na primeira execução.

## Rodar (PC, Termux no celular/tablet)

Requisitos: Node.js e Python 3 (no Termux: `pkg install nodejs python git`).

```bash
git clone https://github.com/JoseJesusNetero/python-quest-teste.git
cd python-quest-teste
npm install
npm start
```

`npm start` instala o Flask (se faltar), inicia a API em `http://localhost:5055` (cria `database.db` com todas
as tabelas) e inicia o Expo. Abra no navegador (tecla `w`) ou no Expo Go.

Para rodar só a API: `python app.py`.

## Banco de dados (SQLite)

| Tabela         | Conteúdo                                        |
| -------------- | ----------------------------------------------- |
| `users`        | e-mail, hash da senha, e-mail confirmado        |
| `profiles`     | nome de usuário, XP, estrelas, nível            |
| `xp_events`    | histórico de XP ganho                           |
| `sessions`     | sessões de login (token, expiração)             |
| `email_tokens` | tokens de confirmação de e-mail                 |
| `email_outbox` | e-mails simulados (modo de teste, sem SMTP)     |

## Segurança e erros

- Senhas com hash `werkzeug.security` (pbkdf2).
- Cadastro exige senha e confirmação iguais; e-mail duplicado retorna "E-mail já cadastrado".
- Login informa "E-mail não cadastrado", "Senha incorreta" ou "e-mail não confirmado".
- Toda chamada SQL tem `try/except`; o cliente sempre recebe um JSON com mensagem clara.

## E-mail de confirmação

O token é gravado no SQLite. Sem SMTP, o link é **impresso no terminal**, aparece no app como botão
"Modo de teste local" e fica em `GET /api/dev/outbox`. Para enviar e-mail de verdade defina
`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` e `SMTP_FROM` antes de iniciar.

## API em outro endereço

Defina `EXPO_PUBLIC_API_URL=http://IP:5055` antes de `npm start` (por padrão o app detecta o IP do Expo).
