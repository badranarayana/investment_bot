import { Order } from "../types";

type OrdersTableProps = {
  orders: Order[];
};

export function OrdersTable({ orders }: OrdersTableProps) {
  if (orders.length === 0) {
    return <div className="empty-state">No orders yet.</div>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Side</th>
            <th>Type</th>
            <th>Price</th>
            <th>Qty</th>
            <th>Tag</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order, index) => (
            <tr key={`${order.tag}-${index}`}>
              <td>{order.symbol}</td>
              <td className={`pill pill--${order.side.toLowerCase()}`}>
                {order.side}
              </td>
              <td>{order.order_type}</td>
              <td>{order.price ?? "-"}</td>
              <td>{order.quantity}</td>
              <td>{order.tag}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
