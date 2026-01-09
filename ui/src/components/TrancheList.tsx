import { Tranche } from "../types";

type TrancheListProps = {
  tranches: Tranche[];
};

export function TrancheList({ tranches }: TrancheListProps) {
  if (tranches.length === 0) {
    return <div className="empty-state">No tranche signals yet.</div>;
  }

  return (
    <div
      className={`tranche-list ${
        tranches.length > 5 ? "tranche-list--two" : ""
      }`}
    >
      {tranches.map((tranche, index) => (
        <div className="tranche-card" key={`${tranche.symbol}-${index}`}>
          <div className="tranche-card__head">
            <span className="tranche-card__symbol">{tranche.symbol}</span>
            <span className="tranche-card__badge">
              Tranche {tranche.tranche_number}
            </span>
          </div>
          <div className="tranche-card__body">
            <span>Entry: {tranche.entry_zone[0]} - {tranche.entry_zone[1]}</span>
            <span>Stop: {tranche.stop_price}</span>
            <span>{formatTime(tranche.timestamp)}</span>
          </div>
        </div>
      ))}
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
