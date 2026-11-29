import React from "react";
import type { Shot } from "../../api/types";

const ShotChart: React.FC<{ shots: Shot[] }> = ({ shots }) => {
    return (
        <div className="bg-white rounded-lg">
            <div className="relative w-full" style={{ paddingBottom: '94%' }}>
                {/* Basketball court background image */}
                <img
                    src="/basketball-court.png"
                    alt="Basketball Court"
                    className="absolute inset-0 w-full h-full object-cover"
                />

                {/* SVG overlay for shots */}
                <svg
                    viewBox="0 0 500 470"
                    className="absolute inset-0 w-full h-full"
                    preserveAspectRatio="xMidYMid meet"
                >
                    {/* Shots */}
                    {shots.map((shot, idx) => {
                        // NBA API coordinates:
                        // x: 0-100 (0 = basket, 100 = opposite basket)
                        // y: 0-100 (0 = left sideline, 50 = center, 100 = right sideline)

                        let x = shot.x;
                        let y = shot.y;

                        // If shot is from far half (x > 50), mirror to our half
                        if (x > 50) {
                            x = 100 - x;  // Mirror X (distance from basket)
                            y = 100 - y;  // Mirror Y (left-right flip)
                        }

                        // Invert Y so left becomes right and vice versa
                        y = 100 - y;

                        // Map coordinates to SVG (half court):
                        // x (0-50) -> vertical (10-460) - distance from basket
                        // y (0-100) -> horizontal (25-475) - left to right
                        const svgX = 25 + (y * 450 / 100);  // Y API -> X SVG (horizontal)
                        const svgY = 10 + (x * 2 * 450 / 100);  // X API -> Y SVG (vertical, scaled for half court)

                        const isMade = shot.shotResult === "Made";

                        return (
                            <g key={idx}>
                                <circle
                                    cx={svgX}
                                    cy={svgY}
                                    r="8"
                                    fill={isMade ? "#10b981" : "#ef4444"}
                                    opacity="0.9"
                                    stroke="white"
                                    strokeWidth="2.5"
                                    className="hover:opacity-100 transition-opacity cursor-pointer"
                                >
                                    <title>{shot.description}</title>
                                </circle>
                            </g>
                        );
                    })}
                </svg>
            </div>
            <div className="flex items-center justify-center gap-6 mt-3 text-xs pb-2">
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded-full bg-green-500 border border-white"></div>
                    <span className="font-medium text-gray-700">Made ({shots.filter(s => s.shotResult === "Made").length})</span>
                </div>
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded-full bg-red-500 border border-white"></div>
                    <span className="font-medium text-gray-700">Missed ({shots.filter(s => s.shotResult === "Missed").length})</span>
                </div>
            </div>
        </div>
    );
};


export default ShotChart;
