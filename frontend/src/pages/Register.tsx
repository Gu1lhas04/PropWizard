import { API_URL } from "../lib/api";
// Register.tsx
import React, { useState } from "react";
import { AuthForm } from "@/components/AuthForm";
import { useNavigate } from "react-router-dom";
import { ApiError } from "../api/client";
import { useRegister } from "../api/session";

const Register: React.FC = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const register = useRegister();

  const handleRegister = async () => {
    setError("");
    if (password !== confirmPassword) {
      setError("As passwords não coincidem!");
      return;
    }

    try {
      await register.mutateAsync({ email, password });
      navigate("/login?registered=success");
    } catch (e) {
      setError(e instanceof ApiError ? e.detail || "Erro no registo" : "Erro ao conectar ao backend");
    }
  };

  return (
    <AuthForm
      fields={[
        { name: "email", label: "Email", value: email, onChange: (e) => setEmail(e.target.value) },
        { name: "password", label: "Password", type: "password", value: password, onChange: (e) => setPassword(e.target.value) },
        { name: "confirmPassword", label: "Confirmar Password", type: "password", value: confirmPassword, onChange: (e) => setConfirmPassword(e.target.value) },
      ]}
      buttonText="Criar Conta"
      onSubmit={handleRegister}
      error={error}
      switchText="Já tens conta?"
      switchLink="/login"
      dividerText="ou regista-te com"
      onGoogleClick={() => (window.location.href = `${API_URL}/api/auth/google/`)}
    />
  );
};


export default Register;