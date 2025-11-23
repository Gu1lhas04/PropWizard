import React, { useState } from "react";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { FiChevronLeft, FiChevronRight, FiCalendar } from "react-icons/fi";

interface DateNavigatorProps {
    selectedDate: Date;
    onPrevDay: () => void;
    onNextDay: () => void;
    onDateChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
    dateInputRef: React.RefObject<HTMLInputElement | null>;
}

export const DateNavigator: React.FC<DateNavigatorProps> = ({
    selectedDate,
    onPrevDay,
    onNextDay,
    onDateChange,
    dateInputRef
}) => {
    const [showPicker, setShowPicker] = useState(false);

    const handleDateSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        onDateChange(e);
        setShowPicker(false);
    };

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
                        <button
                            onClick={() => setShowPicker((prev) => !prev)}
                            className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-bold rounded-xl hover:shadow-lg transition-all flex items-center gap-2"
                        >
                            <FiCalendar size={20} />
                            {format(selectedDate, "EEEE, dd 'de' MMMM", { locale: ptBR }).toUpperCase()}
                        </button>

                        {showPicker && (
                            <div className="absolute top-full mt-2 right-0 z-50 bg-white rounded-xl shadow-2xl border border-gray-200 p-4 min-w-[280px]">
                                <div className="flex items-center justify-between mb-3">
                                    <h3 className="text-sm font-semibold text-gray-700">Selecionar Data</h3>
                                    <button
                                        onClick={() => setShowPicker(false)}
                                        className="text-gray-400 hover:text-gray-600 transition-colors"
                                    >
                                        ✕
                                    </button>
                                </div>
                                <input
                                    ref={dateInputRef}
                                    type="date"
                                    value={format(selectedDate, "yyyy-MM-dd")}
                                    onChange={handleDateSelect}
                                    className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-700 font-medium"
                                    style={{
                                        colorScheme: 'light'
                                    }}
                                />
                                <div className="mt-3 pt-3 border-t border-gray-100">
                                    <button
                                        onClick={() => {
                                            const today = new Date();
                                            const event = {
                                                target: {
                                                    value: format(today, "yyyy-MM-dd")
                                                }
                                            } as React.ChangeEvent<HTMLInputElement>;
                                            handleDateSelect(event);
                                        }}
                                        className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 font-medium rounded-lg transition-colors text-sm"
                                    >
                                        Hoje
                                    </button>
                                </div>
                            </div>
                        )}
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
