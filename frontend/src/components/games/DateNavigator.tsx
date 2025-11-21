import React from "react";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { FiChevronLeft, FiChevronRight } from "react-icons/fi";

interface DateNavigatorProps {
    selectedDate: Date;
    onPrevDay: () => void;
    onNextDay: () => void;
    onDateChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
    onDateClick: () => void;
    dateInputRef: React.RefObject<HTMLInputElement | null>;
}

export const DateNavigator: React.FC<DateNavigatorProps> = ({
    selectedDate,
    onPrevDay,
    onNextDay,
    onDateChange,
    onDateClick,
    dateInputRef
}) => {
    return (
        <header className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 mb-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-black text-gray-900 mb-1">Próximos Jogos</h1>
                    <p className="text-sm text-gray-500">Acompanhe o calendário da NBA</p>
                </div>

                <div className="flex items-center gap-3">
                    <button
                        onClick={onPrevDay}
                        className="p-2 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors border border-gray-200"
                        aria-label="Dia anterior"
                    >
                        <FiChevronLeft size={24} />
                    </button>

                    <div className="relative">
                        <input
                            ref={dateInputRef}
                            type="date"
                            value={format(selectedDate, "yyyy-MM-dd")}
                            onChange={onDateChange}
                            className="absolute opacity-0 pointer-events-none"
                        />
                        <button
                            onClick={onDateClick}
                            className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-bold rounded-xl hover:shadow-lg transition-all"
                        >
                            {format(selectedDate, "EEEE, dd 'de' MMMM", { locale: ptBR }).toUpperCase()}
                        </button>
                    </div>

                    <button
                        onClick={onNextDay}
                        className="p-2 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors border border-gray-200"
                        aria-label="Próximo dia"
                    >
                        <FiChevronRight size={24} />
                    </button>
                </div>
            </div>
        </header>
    );
};
