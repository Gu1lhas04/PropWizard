export const formatGameTime = (clock: string, period: number) => {
    const match = clock?.match(/PT(\d+)M(\d+(?:\.\d+)?)S/);
    if (!match) return `Q${period} ${clock}`;

    const minutes = match[1];
    const seconds = Math.floor(parseFloat(match[2])).toString().padStart(2, '0');

    return `Q${period} ${minutes}:${seconds}`;
};

