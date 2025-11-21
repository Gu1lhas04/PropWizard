import React from "react";
import logo from "../assets/logo.png";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

interface Field {
  name: string;
  label: string;
  type?: string;
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
}

interface AuthFormProps {
  fields: Field[];
  buttonText: string;
  onSubmit: () => void;
  error?: string;
  switchText: string;
  switchLink: string;
  dividerText: string;
  onGoogleClick?: () => void;
}

export const AuthForm: React.FC<AuthFormProps> = ({
  fields,
  buttonText,
  onSubmit,
  error,
  switchText,
  switchLink,
  dividerText,
  onGoogleClick,
}) => {
  return (
    <div className="h-screen w-screen bg-linear-to-br from-gray-900 via-blue-900 to-orange-900 flex items-center justify-center relative overflow-hidden">

      <Card className="w-full max-w-md h-full md:h-auto shadow-2xl bg-white/95 backdrop-blur-sm p-8 relative z-10 flex flex-col justify-center">
        {/* Header */}
        <div className="text-center">
          <div className="flex justify-center">
            <img src={logo} alt="PropWizard" className="h-64 w-auto drop-shadow-lg" />
          </div>

          <p className="text-gray-600 text-sm font-medium">NBA Props & Betting Analytics</p>
          <div className="flex gap-2 justify-center">
            <Badge variant="secondary" className="text-xs">Live Stats</Badge>
            <Badge variant="secondary" className="text-xs">AI Predictions</Badge>
          </div>
        </div>

        {/* Form */}
        <div className="space-y-4">
          {fields.map((field) => (
            <div key={field.name}>
              <label className="text-sm font-semibold text-gray-700 mb-2 block">{field.label}</label>
              <Input
                placeholder={field.label}
                type={field.type || "text"}
                value={field.value}
                onChange={field.onChange}
                className="border-2 focus:border-blue-500"
              />
            </div>
          ))}

          {error && <p className="text-red-500 text-sm">{error}</p>}

          <Button
            onClick={onSubmit}
            className="w-full bg-linear-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white font-bold py-6 text-lg shadow-lg"
          >

            {buttonText}
          </Button>

          {/* Google OAuth - unificado */}
          {onGoogleClick && (
            <Button
              variant="google"
              onClick={onGoogleClick}
              className="w-full py-6 text-lg font-semibold flex items-center justify-center gap-2"
            >
              <svg className="w-6 h-6" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
              </svg>
              Entrar com Google
            </Button>
          )}

          {/* Divider */}
          <div className="relative my-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-300"></div>
            </div>
            <div className="relative flex justify-center text-sm">
              <span className="px-4 bg-white text-gray-500 font-medium">{dividerText}</span>
            </div>
          </div>

          {/* Switch link */}
          <div className="mt-8 text-center">
            <p className="text-sm text-gray-500">
              {switchText}{" "}
              <a href={switchLink} className="text-blue-600 hover:text-blue-700 font-semibold hover:underline">
                {switchLink.includes("login") ? "Inicia Sessão" : "Regista-te"}
              </a>
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
};
