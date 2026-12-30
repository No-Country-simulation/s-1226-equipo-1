import type { ComponentProps, CSSProperties } from "react";

import { TableCell } from "./table-cell.js";
import type {
  TableCellContext,
  TableCellPropsOverride,
  TableColumn,
} from "./types.js";

type TableRowProps<Row> = Omit<
  ComponentProps<"tr">,
  "style" | "className" | "children"
> & {
  row: Row;
  rowIndex: number;
  columns: TableColumn<Row>[];
  showVerticalDividers: boolean;
  getCellProps?: (context: TableCellContext<Row>) => TableCellPropsOverride;
  className?: string;
  style?: CSSProperties;
};

export function TableRow<Row>({
  row,
  rowIndex,
  columns,
  showVerticalDividers,
  getCellProps,
  className,
  style,
  ...rest
}: TableRowProps<Row>) {
  return (
    <tr {...rest} className={className} style={style}>
      {columns.map((column, columnIndex) => (
        <TableCell
          key={column.key}
          row={row}
          rowIndex={rowIndex}
          column={column}
          columnIndex={columnIndex}
          columnsCount={columns.length}
          showVerticalDividers={showVerticalDividers}
          getCellProps={getCellProps}
        />
      ))}
    </tr>
  );
}
