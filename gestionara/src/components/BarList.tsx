type BarListProps = {
    rows: { key: string; label: string; value: number }[];
    unit: string;
}

// Barres horizontales : une seule couleur, la longueur porte la valeur
export default function BarList({ rows, unit }: BarListProps) {
    const max = Math.max(1, ...rows.map((row) => row.value));
    const total = rows.reduce((sum, row) => sum + row.value, 0);

    return(
        <ul className="bar-list">
            {rows.map((row) => (
                <li key={row.key} title={`${row.label} : ${row.value} ${unit}`}>
                    <span className="bar-list-label">{row.label}</span>
                    <span className="bar-list-value">
                        <strong>{row.value}</strong>
                        {total > 0 && <small> · {Math.round(row.value / total * 100)} %</small>}
                    </span>
                    <span className="bar-list-track" aria-hidden="true">
                        {row.value > 0 && <span className="bar-list-bar" style={{ width: `${row.value / max * 100}%` }} />}
                    </span>
                </li>
            ))}
        </ul>
    );
}
