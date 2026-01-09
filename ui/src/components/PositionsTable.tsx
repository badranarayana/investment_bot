import { Position } from "../types";

type PositionsTableProps = {
  positions: Position[];
  selectedSymbol?: string | null;
  onSelectSymbol?: (symbol: string) => void;
};

export function PositionsTable({
  positions,
  selectedSymbol,
  onSelectSymbol,
}: PositionsTableProps) {
  if (positions.length === 0) {
    return <div className="empty-state">No positions yet.</div>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Dir</th>
            <th>Entry</th>
            <th>Stop</th>
            <th>Qty</th>
            <th>Status</th>
            <th>Time</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((position, index) => (
            <tr
              key={`${position.symbol}-${position.timestamp}-${index}`}
              className={
                selectedSymbol === position.symbol ? "row--selected" : undefined
              }
            >
              <td>
                <button
                  type="button"
                  className="table-link"
                  onClick={() => onSelectSymbol?.(position.symbol)}
                >
                  {position.symbol}
                </button>
              </td>
              <td className={`pill pill--${position.direction.toLowerCase()}`}>
                {position.direction}
              </td>
              <td>{position.entry_price}</td>
              <td>{position.stop_price}</td>
              <td>{position.initial_quantity}</td>
              <td>{position.status}</td>
              <td>{formatTime(position.timestamp)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}
