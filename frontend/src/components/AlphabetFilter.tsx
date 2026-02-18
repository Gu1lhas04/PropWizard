import React from "react";

interface Props {
  selectedLetter: string | null;
  onSelectLetter: (letter: string | null) => void;
}

const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

const AlphabetFilter: React.FC<Props> = ({ selectedLetter, onSelectLetter }) => {
  return (
    <div className="flex flex-wrap gap-2">
      {alphabet.map((letter) => (
        <button
          key={letter}
          onClick={() => onSelectLetter(letter === selectedLetter ? null : letter)}
          className="px-3 py-1 rounded font-semibold transition-colors"
          style={{
            backgroundColor: selectedLetter === letter ? "var(--pw-accent)" : "var(--pw-surface-alt)",
            color: selectedLetter === letter ? "var(--pw-accent-text)" : "var(--pw-text-secondary)",
          }}
        >
          {letter}
        </button>
      ))}
    </div>
  );
};

export default AlphabetFilter;
