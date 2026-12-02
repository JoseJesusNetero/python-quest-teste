# Python Quest

App de aprendizado de Python (Expo + React Native) com backend local em **Java Spring Boot + banco H2 em arquivo**.
Nenhum serviço de nuvem é usado: contas, perfis, XP e sessões ficam em `backend/data/pythonquestdb.mv.db`,
criado automaticamente na primeira execução.

## Rodar (PC ou Termux)

Requisitos: Node.js, **Java 17+** e **Maven**.

Termux (celular/tablet):

```bash
pkg update
pkg install nodejs git openjdk-17 maven
git clone https://github.com/JoseJesusNetero/python-quest-teste.git
cd python-quest-teste
npm install
npm start
```

`npm start` compila o backend (só na primeira vez ou quando o código muda), inicia a API em
`http://localhost:5055` e inicia o Expo (`npx expo start`). Abra no navegador (tecla `w`) ou no Expo Go.

Rodar separado, em dois terminais (ou duas sessões do Termux):

```bash
npm run api     # só o backend Spring Boot
npm run expo    # só o app (npx expo start)
```

Ou direto com Maven: `cd backend && mvn spring-boot:run`.

## Backend (`backend/`)

```
com.pythonquest
├── controller   AuthController, ProfileController, ConfirmPageController
├── service      AuthService, ProfileService, SessionService, EmailService
├── repository   Spring Data JPA (users, e-mail tokens, sessions, xp events)
├── model        entidades JPA
├── dto          requests/responses
├── mapper       UserMapper (entidade -> DTO)
├── exception    ApiException + GlobalExceptionHandler (erros sempre em JSON, em português)
└── config       CORS liberado para o Expo, BCrypt, limpeza inicial
```

| Endpoint                | O que faz                                                                  |
| ----------------------- | -------------------------------------------------------------------------- |
| `POST /api/register`    | cadastro (valida senhas iguais, mínimo 6, e-mail e usuário únicos)         |
| `POST /api/login`       | login (diferencia "E-mail não encontrado" e "Senha incorreta")             |
| `POST /api/confirm`     | confirma o e-mail pelo token e já devolve a sessão (login automático)      |
| `POST /api/resend`      | reenvia o e-mail de confirmação                                            |
| `GET  /api/me`          | perfil do jogador logado (`/api/profile` é um alias)                       |
| `POST /api/xp`          | soma XP de uma lição `{ "amount": 100, "source": "lesson1" }`              |
| `POST /api/logout`      | encerra a sessão                                                           |
| `GET  /confirm?token=`  | página simples para o link do e-mail (abre no navegador)                   |

- Senhas com BCrypt. Sessões por token (`Authorization: Bearer ...`).
- Cada lição (`source`) rende XP uma única vez; a resposta traz `awarded: true/false`.
- Banco: `jdbc:h2:file:./data/pythonquestdb` (relativo a `backend/`). Mude a pasta com `PQ_DATA_DIR=/caminho`.
- Porta: `API_PORT` (padrão 5055).

## E-mail de confirmação

O token é gravado no banco. **Sem SMTP** o e-mail é simulado: o link aparece no terminal e o app mostra o botão
"Modo de teste local" para confirmar com um toque. Nada trava.

- Para pular a etapa de e-mail no desenvolvimento: `PQ_AUTO_CONFIRM=true npm start` (a conta já nasce confirmada e entra direto).
- Para enviar e-mail de verdade, defina `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` e `SMTP_FROM` antes de iniciar.

## Celular físico

O app descobre o IP do computador pelo Expo. Para apontar para outra API: `EXPO_PUBLIC_API_URL=http://IP:5055 npm start`.
