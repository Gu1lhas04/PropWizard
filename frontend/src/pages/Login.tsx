import { API_URL } from "../lib/api";
// Login.tsx
import React, { useState, useEffect } from "react";
import { AuthForm } from "@/components/AuthForm";
import { useNavigate } from "react-router-dom";

const Login: React.FC = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("login") === "success") {
      navigate(`/dashboard?login=success&email=${params.get("email")}`);
    }
  }, [navigate]);

  const handleLogin = async () => {
    setError("");
    try {
      const res = await fetch(`${API_URL}/api/auth/email/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Erro no login");
        return;
      }
      localStorage.setItem("token", data.token);
      navigate(`/dashboard`);
    } catch {
      setError("Erro ao conectar ao backend");
    }
  };

  return (
    <AuthForm
      fields={[
        { name: "email", label: "Email", value: email, onChange: (e) => setEmail(e.target.value) },
        { name: "password", label: "Password", type: "password", value: password, onChange: (e) => setPassword(e.target.value) },
      ]}
      buttonText="Entrar"
      onSubmit={handleLogin}
      error={error}
      switchText="Ainda não tens conta?"
      switchLink="/register"
      dividerText="ou continua com"
      onGoogleClick={() => (window.location.href = `${API_URL}/api/auth/google/`)}
    />
  );
};

export default Login;