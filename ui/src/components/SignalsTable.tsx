import { Signal } from "../types";

type SignalsTableProps = {
  signals: Signal[];
};

export function SignalsTable({ signals }: SignalsTableProps) {
  if (signals.length === 0) {
    return <div className="empty-state">No signals yet.</div>;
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
            <th>Strategy</th>
            <th>Time</th>
          </tr>
        </thead>
        <tbody>
          {signals.map((signal, index) => (
            <tr key={`${signal.symbol}-${signal.timestamp}-${index}`}>
              <td>{signal.symbol}</td>
              <td className={`pill pill--${signal.direction.toLowerCase()}`}>
                {signal.direction}
              </td>
              <td>
                {signal.entry_zone[0]} - {signal.entry_zone[1]}
              </td>
              <td>{signal.invalidation_price}</td>
              <td>{signal.strategy_name}</td>
              <td>{formatTime(signal.timestamp)}</td>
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
