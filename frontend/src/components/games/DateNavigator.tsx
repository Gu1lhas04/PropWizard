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
        <header className="rounded-2xl shadow-sm p-2 md:p-6 mb-3 md:mb-6" style={{ backgroundColor: "var(--pw-surface)", border: "1px solid var(--pw-border)" }}>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="hidden md:block">
                    <h1 className="text-2xl md:text-3xl font-black mb-1" style={{ color: "var(--pw-text)" }}>Próximos Jogos</h1>
                    <p className="text-sm" style={{ color: "var(--pw-text-muted)" }}>Acompanhe o calendário da NBA</p>
                </div>

                <div className="flex items-center gap-2 md:gap-3">
                    <button
                        onClick={onPrevDay}
                        className="p-2 rounded-lg transition-colors"
                        style={{ backgroundColor: "var(--pw-surface-alt)", border: "1px solid var(--pw-border)", color: "var(--pw-text)" }}
                        aria-label="Dia anterior"
                    >
                        <FiChevronLeft size={24} />
                    </button>

                    <div className="relative flex-1 md:flex-none">
                        <button
                            onClick={() => setShowPicker((prev) => !prev)}
                            className="w-full justify-center px-3 md:px-6 py-2.5 md:py-3 text-sm md:text-base font-bold rounded-xl hover:shadow-lg transition-all flex items-center gap-2"
                            style={{ backgroundColor: "var(--pw-accent)", color: "var(--pw-accent-text)" }}
                        >
                            <FiCalendar size={20} />
                            <span className="md:hidden">{format(selectedDate, "EEE, dd MMM", { locale: ptBR }).toUpperCase()}</span>
                            <span className="hidden md:inline">{format(selectedDate, "EEEE, dd 'de' MMMM", { locale: ptBR }).toUpperCase()}</span>
                        </button>

                        {showPicker && (
                            <div className="absolute top-full mt-2 right-0 z-50 rounded-xl shadow-2xl p-4 min-w-[280px]" style={{ backgroundColor: "var(--pw-surface)", border: "1px solid var(--pw-border)" }}>
                                <div className="flex items-center justify-between mb-3">
                                    <h3 className="text-sm font-semibold" style={{ color: "var(--pw-text-secondary)" }}>Selecionar Data</h3>
                                    <button
                                        onClick={() => setShowPicker(false)}
                                        className="transition-colors"
                                        style={{ color: "var(--pw-text-muted)" }}
                                    >
                                        ✕
                                    </button>
                                </div>
                                <input
                                    ref={dateInputRef}
                                    type="date"
                                    value={format(selectedDate, "yyyy-MM-dd")}
                                    onChange={handleDateSelect}
                                    className="w-full p-3 rounded-lg focus:outline-none focus:ring-2 font-medium"
                                    style={{
                                        backgroundColor: "var(--pw-input-bg)",
                                        border: "1px solid var(--pw-input-border)",
                                        color: "var(--pw-text)",
                                        colorScheme: 'auto'
                                    }}
                                />
                                <div className="mt-3 pt-3" style={{ borderTop: "1px solid var(--pw-border)" }}>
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
                                        className="w-full px-4 py-2 font-medium rounded-lg transition-colors text-sm"
                                        style={{ backgroundColor: "var(--pw-surface-alt)", color: "var(--pw-text-secondary)" }}
                                    >
                                        Hoje
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>

                    <button
                        onClick={onNextDay}
                        className="p-2 rounded-lg transition-colors"
                        style={{ backgroundColor: "var(--pw-surface-alt)", border: "1px solid var(--pw-border)", color: "var(--pw-text)" }}
                        aria-label="Próximo dia"
                    >
                        <FiChevronRight size={24} />
                    </button>
                </div>
            </div>
        </header>
    );
};
