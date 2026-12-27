import { FiArrowLeft } from "react-icons/fi";

interface BackButtonProps {
  onClick?: () => void;
}

export default function BackButton({ onClick }: BackButtonProps) {
  return (
    <button
      onClick={onClick ?? (() => window.history.back())}
      className="
        inline-flex 
        items-center 
        gap-2 
 px-2.5 md:px-4
        py-2 
        bg-linear-to-r 
        from-blue-500 
        to-indigo-600 
        text-white 
        font-semibold 
        rounded-lg 
        shadow-md 
        hover:from-blue-600 
        hover:to-indigo-700 
        hover:shadow-lg 
        transition 
        duration-300 
        transform 
        hover:-translate-y-0.5
      "
    >
      <FiArrowLeft className="w-4 h-4" />
      <span className="hidden md:inline">Voltar</span>
    </button>
  );
}
