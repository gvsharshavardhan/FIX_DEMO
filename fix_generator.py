#!/usr/bin/env python3
"""
Synthetic FIX log generator for FX trading orders.
Generates realistic FIX 4.4 messages in log format.
"""

import random
import datetime
from typing import List
from pathlib import Path


class FIXLogGenerator:
    """Generate synthetic FIX order logs for testing."""

    def __init__(self, seed: int = 42):
        """Initialize generator with optional seed for reproducibility."""
        random.seed(seed)
        self.msg_seq_num = 1

        # Common FX currency pairs
        self.symbols = [
            "EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF",
            "AUD/USD", "USD/CAD", "NZD/USD", "EUR/GBP"
        ]

        # Order types
        self.order_types = ["1", "2"]  # Market, Limit
        self.sides = ["1", "2"]  # Buy, Sell
        self.time_in_force = ["0", "1", "3"]  # Day, IOC, FOK

        # Market participants
        self.senders = ["TRADER_001", "TRADER_002", "TRADER_003"]
        self.targets = ["EXCHANGE_NYSE", "EXCHANGE_LSE"]

    def _generate_fix_tag(self, tag: int, value: str) -> str:
        """Format FIX tag=value pair."""
        return f"{tag}={value}"

    def _generate_fix_message(self, msg_type: str, fields: dict) -> str:
        """Generate a complete FIX message."""
        # FIX message header
        fix_msg = [
            self._generate_fix_tag(8, "FIX.4.4"),
            self._generate_fix_tag(35, msg_type),
            self._generate_fix_tag(49, random.choice(self.senders)),
            self._generate_fix_tag(56, random.choice(self.targets)),
            self._generate_fix_tag(34, str(self.msg_seq_num)),
            self._generate_fix_tag(52, datetime.datetime.now().strftime("%Y%m%d-%H:%M:%S.%f")[:-3]),
        ]

        # Add custom fields
        for tag, value in fields.items():
            fix_msg.append(self._generate_fix_tag(tag, str(value)))

        # Calculate BodyLength (tag 9) - approximate
        body_length = sum(len(item) + 1 for item in fix_msg[2:])  # Exclude BeginString and BodyLength
        fix_msg.insert(1, self._generate_fix_tag(9, str(body_length)))

        # Add CheckSum (tag 10) - simplified
        checksum = sum(ord(c) for c in "".join(fix_msg)) % 256
        fix_msg.append(self._generate_fix_tag(10, f"{checksum:03d}"))

        self.msg_seq_num += 1
        return "|".join(fix_msg)

    def generate_new_order_single(self) -> str:
        """Generate a NewOrderSingle (D) message."""
        symbol = random.choice(self.symbols)
        side = random.choice(self.sides)
        order_type = random.choice(self.order_types)

        # Generate reasonable price and quantity
        base_price = random.uniform(1.0, 2.0)
        quantity = random.randint(10000, 1000000)

        fields = {
            11: f"ORDER_{self.msg_seq_num:06d}",  # ClOrdID
            55: symbol,  # Symbol
            54: side,  # Side
            38: quantity,  # OrderQty
            40: order_type,  # OrdType
            59: random.choice(self.time_in_force),  # TimeInForce
        }

        # Add price for limit orders
        if order_type == "2":
            fields[44] = round(base_price, 5)  # Price

        return self._generate_fix_message("D", fields)

    def generate_order_cancel_replace(self, orig_clordid: str) -> str:
        """Generate an OrderCancelReplaceRequest (G) message."""
        symbol = random.choice(self.symbols)
        quantity = random.randint(5000, 500000)

        fields = {
            11: f"ORDER_{self.msg_seq_num:06d}",  # ClOrdID (new)
            41: orig_clordid,  # OrigClOrdID
            55: symbol,  # Symbol
            38: quantity,  # OrderQty
            44: round(random.uniform(1.0, 2.0), 5),  # Price
        }

        return self._generate_fix_message("G", fields)

    def generate_order_cancel(self, clordid: str, symbol: str) -> str:
        """Generate an OrderCancelRequest (F) message."""
        fields = {
            11: f"CANCEL_{self.msg_seq_num:06d}",  # ClOrdID
            41: clordid,  # OrigClOrdID
            55: symbol,  # Symbol
        }

        return self._generate_fix_message("F", fields)

    def generate_execution_report(self, clordid: str, symbol: str,
                                  side: str, quantity: int,
                                  exec_type: str = "0") -> str:
        """Generate an ExecutionReport (8) message."""
        executed_qty = random.randint(1000, quantity)
        avg_price = round(random.uniform(1.0, 2.0), 5)

        fields = {
            11: clordid,  # ClOrdID
            17: f"EXEC_{self.msg_seq_num:06d}",  # ExecID
            37: f"ORD_{self.msg_seq_num:06d}",  # OrderID
            55: symbol,  # Symbol
            54: side,  # Side
            38: quantity,  # OrderQty
            14: executed_qty,  # CumQty
            6: avg_price,  # AvgPx
            150: exec_type,  # ExecType
            39: "0" if exec_type == "0" else "2",  # OrdStatus (New/Filled)
        }

        return self._generate_fix_message("8", fields)

    def generate_log_file(self, num_orders: int, output_path: Path) -> None:
        """Generate a complete FIX log file with various message types."""
        orders = []  # Track orders for generating related messages

        with open(output_path, 'w') as f:
            for i in range(num_orders):
                # Generate new order - will create its own ClOrdID
                symbol = random.choice(self.symbols)
                side = random.choice(self.sides)
                order_type = random.choice(self.order_types)
                quantity = random.randint(10000, 1000000)
                clordid = f"ORDER_{self.msg_seq_num:06d}"  # Predict ClOrdID based on seq num

                # New Order Single
                new_order = self.generate_new_order_single()
                f.write(f"{datetime.datetime.now().isoformat()}|{new_order}\n")

                # Extract ClOrdID from generated message (for consistency)
                # Format: 11=ORDER_XXXXXX
                for part in new_order.split('|'):
                    if part.startswith('11='):
                        clordid = part.split('=', 1)[1]
                        break

                orders.append({
                    'clordid': clordid,
                    'symbol': symbol,
                    'side': side,
                    'quantity': quantity,
                })

                # Occasionally generate execution reports
                if random.random() > 0.3:  # 70% chance
                    exec_report = self.generate_execution_report(
                        clordid, symbol, side, quantity,
                        exec_type="0" if random.random() > 0.5 else "2"
                    )
                    f.write(f"{datetime.datetime.now().isoformat()}|{exec_report}\n")

                # Occasionally cancel or modify orders
                if random.random() > 0.7 and orders:  # 30% chance
                    orig_order = random.choice(orders)
                    if random.random() > 0.5:
                        cancel = self.generate_order_cancel(
                            orig_order['clordid'], orig_order['symbol']
                        )
                        f.write(f"{datetime.datetime.now().isoformat()}|{cancel}\n")
                    else:
                        replace = self.generate_order_cancel_replace(
                            orig_order['clordid']
                        )
                        f.write(f"{datetime.datetime.now().isoformat()}|{replace}\n")


def main():
    """CLI entry point for FIX log generation."""
    import argparse

    parser = argparse.ArgumentParser(description="Generate synthetic FIX logs")
    parser.add_argument(
        "--num-orders", "-n", type=int, default=100,
        help="Number of orders to generate (default: 100)"
    )
    parser.add_argument(
        "--output", "-o", type=str, default="fix_logs.txt",
        help="Output file path (default: fix_logs.txt)"
    )
    parser.add_argument(
        "--seed", "-s", type=int, default=42,
        help="Random seed for reproducibility (default: 42)"
    )

    args = parser.parse_args()

    generator = FIXLogGenerator(seed=args.seed)
    generator.generate_log_file(args.num_orders, Path(args.output))
    print(f"Generated {args.num_orders} orders in {args.output}")


if __name__ == "__main__":
    main()

