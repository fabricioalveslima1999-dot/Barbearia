
// Seleciona os formulários e elementos visuais da área de autenticação.
const loginForm = document.getElementById("login-form");
const signupForm = document.getElementById("signup-form");

const formTitle = document.getElementById("form-title");
const formDescription = document.getElementById("form-description");
const authMessage = document.getElementById("auth-message");

const showSignup = document.getElementById("show-signup");
const showLogin = document.getElementById("show-login");
const forgotPassword = document.getElementById("forgot-password");
const loginEmail = document.getElementById("login-email");

// Limpa a mensagem de feedback atual do formulário.
function clearMessage() {
  authMessage.textContent = "";
}

// Alterna para o painel de login.
function openLogin() {
  loginForm.classList.remove("hidden");
  signupForm.classList.add("hidden");

  formTitle.textContent = "Bem-vindo de volta";
  formDescription.textContent =
    "Entre na sua conta para continuar.";

  clearMessage();
}

// Alterna para o painel de cadastro.
function openSignup() {
  signupForm.classList.remove("hidden");
  loginForm.classList.add("hidden");

  formTitle.textContent = "Crie sua conta";
  formDescription.textContent =
    "Cadastre-se para aproveitar o Barber Club.";

  clearMessage();
}

showSignup.addEventListener("click", openSignup);
showLogin.addEventListener("click", openLogin);

// Simula a recuperação de senha e valida o e-mail informado.
forgotPassword.addEventListener("click", function () {
  if (!loginEmail.value || !loginEmail.validity.valid) {
    authMessage.textContent = "Informe um e-mail válido para recuperar sua senha.";
    loginEmail.focus();
    return;
  }

  authMessage.textContent =
    "A recuperação de senha precisa ser configurada antes de funcionar.";
});

// Ao submeter o login, mostra estado pendente até a autenticação real existir.
loginForm.addEventListener("submit", function (event) {
  event.preventDefault();

  authMessage.textContent =
    "O formulário está pronto. Precisamos configurar a autenticação para entrar.";
});

// Envia o cadastro ao backend, valida senha e mostra feedback ao usuário.
signupForm.addEventListener("submit", function (event) {
  event.preventDefault();

  const submitButton = signupForm.querySelector('button[type="submit"]');
  const password =
    document.getElementById("signup-password").value;

  const confirmPassword =
    document.getElementById("confirm-password").value;

  if (password !== confirmPassword) {
    authMessage.textContent = "As senhas não coincidem.";
    return;
  }

  submitButton.disabled = true;
  submitButton.textContent = "Criando conta...";

  fetch("/api/signup", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      name: document.getElementById("signup-name").value,
      email: document.getElementById("signup-email").value,
      password
    })
  })
    .then(async function (response) {
      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Não foi possível criar sua conta.");
      }

      authMessage.textContent = result.message;
      signupForm.reset();
    })
    .catch(function (error) {
      authMessage.textContent =
        error instanceof TypeError
          ? "Não foi possível conectar ao servidor. Tente novamente."
          : error.message;
    })
    .finally(function () {
      submitButton.disabled = false;
      submitButton.textContent = "Criar minha conta";
    });
});

// Botões de login social ainda não implementados; exibem mensagem informativa.
document.querySelectorAll(".btn-google").forEach(function (button) {
  button.addEventListener("click", function () {
    authMessage.textContent =
      "O acesso com Google precisa ser configurado antes de funcionar.";
  });
});
