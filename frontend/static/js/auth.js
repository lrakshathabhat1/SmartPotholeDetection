
const loginForm = document.getElementById("loginForm");

if (loginForm) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const button = document.getElementById("loginButton");
        const message = document.getElementById("loginMessage");

        button.disabled = true;
        button.textContent = "Signing in...";
        message.textContent = "";
        message.className = "message";

        try {
            const response = await fetch("/auth/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ email, password })
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Login failed.");
            }

            message.textContent = "Login successful. Opening dashboard...";
            message.className = "message success";

            window.location.href = "/dashboard";

        } catch (error) {
            message.textContent = error.message;
            message.className = "message error";

            button.disabled = false;
            button.textContent = "Sign in";
        }
    });
}


/* --------------------------------
   MUNICIPAL EMPLOYEE LOGOUT
-------------------------------- */

const logoutButton = document.getElementById("logoutButton");

if (logoutButton) {

    logoutButton.addEventListener("click", async function () {

        const confirmLogout = window.confirm(
            "Are you sure you want to log out?"
        );

        if (!confirmLogout) {
            return;
        }

        logoutButton.disabled = true;
        logoutButton.querySelector("span").textContent = "Logging out...";

        try {

            const response = await fetch("/auth/logout", {
                method: "POST"
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Logout failed.");
            }

            window.location.replace("/");

        } catch (error) {

            alert(error.message);

            logoutButton.disabled = false;
            logoutButton.querySelector("span").textContent = "Logout";
        }

    });

}

/* --------------------------------
   FORGOT PASSWORD
-------------------------------- */

const forgotPasswordForm = document.getElementById("forgotPasswordForm");

if (forgotPasswordForm) {

    forgotPasswordForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const email = document.getElementById("forgotEmail").value.trim();
        const button = document.getElementById("forgotPasswordButton");
        const message = document.getElementById("forgotPasswordMessage");

        button.disabled = true;
        button.textContent = "Sending...";
        message.textContent = "";
        message.className = "message";

        try {

            const response = await fetch("/auth/forgot-password", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ email })
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Request failed.");
            }

            message.textContent = result.message;
            message.className = "message success";

            button.textContent = "Request submitted";

        } catch (error) {

            message.textContent = error.message;
            message.className = "message error";

            button.disabled = false;
            button.textContent = "Send reset instructions";

        }

    });

}


/* --------------------------------
   RESET PASSWORD
-------------------------------- */

const resetPasswordForm = document.getElementById("resetPasswordForm");

if (resetPasswordForm) {

    resetPasswordForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const token = resetPasswordForm.dataset.token;

        const password = document.getElementById("newPassword").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        const button = document.getElementById("resetPasswordButton");
        const message = document.getElementById("resetPasswordMessage");

        if (password.length < 12) {
            message.textContent = "Password must contain at least 12 characters.";
            message.className = "message error";
            return;
        }

        if (password !== confirmPassword) {
            message.textContent = "Passwords do not match.";
            message.className = "message error";
            return;
        }

        button.disabled = true;
        button.textContent = "Updating password...";
        message.textContent = "";
        message.className = "message";

        try {

            const response = await fetch(
                `/auth/reset-password/${encodeURIComponent(token)}`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        password: password,
                        confirm_password: confirmPassword
                    })
                }
            );

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Password reset failed.");
            }

            message.textContent = result.message;
            message.className = "message success";

            button.textContent = "Password updated";

            setTimeout(() => {
                window.location.href = "/login";
            }, 2000);

        } catch (error) {

            message.textContent = error.message;
            message.className = "message error";

            button.disabled = false;
            button.textContent = "Reset password";

        }

    });

}