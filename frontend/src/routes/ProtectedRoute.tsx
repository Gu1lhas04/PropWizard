import React from "react";
import { Navigate } from "react-router-dom";
import { useMe } from "../api/session";

interface Props {
  children: React.ReactNode;
}

const ProtectedRoute: React.FC<Props> = ({ children }) => {
  const { data: user, isLoading, isError } = useMe();

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-screen">
        Carregando...
      </div>
    );
  }

  if (isError || !user) return <Navigate to="/login" replace />;

  return <>{children}</>;
};

export default ProtectedRoute;
