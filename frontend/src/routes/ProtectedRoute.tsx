import { API_URL } from "../lib/api";
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

interface Props {
  children: React.ReactNode;
}

const ProtectedRoute: React.FC<Props> = ({ children }) => {
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const res = await fetch(`${API_URL}/api/auth/me`, {
          credentials: "include", // envia cookies HttpOnly
        });

        if (!res.ok) {
          navigate("/login"); // redireciona se não autenticado
        } else {
          setLoading(false); // autenticado
        }
      } catch (err) {
        console.error("Erro ao verificar autenticação:", err);
        navigate("/login");
      }
    };

    checkAuth();
  }, [navigate]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-screen">
        Carregando...
      </div>
    ); // podes colocar spinner ou skeleton
  }

  return <>{children}</>;
};

export default ProtectedRoute;
