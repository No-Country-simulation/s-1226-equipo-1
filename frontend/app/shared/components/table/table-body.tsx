import type { ComponentProps, CSSProperties } from "react";
import { buildClassName } from "../../utils/build-class-name.js";
import { TableRow } from "./table-row.js";
import type {
  TableCellContext,
  TableCellPropsOverride,
  TableColumn,
  TableRowKey,
} from "./types.js";
import { getRowKey } from "./utils.js";

type TableBodyProps<Row> = Omit<
  ComponentProps<"tbody">,
  "className" | "children"
> & {
  data: Row[];
  columns: TableColumn<Row>[];
  rowKey?: keyof Row | ((row: Row) => TableRowKey);
  selectedKeys: Set<TableRowKey>;
  selectedRowClassName: string;
  rowClassName?: string | ((row: Row, rowIndex: number) => string);
  rowStyle?: (row: Row, rowIndex: number) => CSSProperties;
  getCellProps?: (context: TableCellContext<Row>) => TableCellPropsOverride;
  showHorizontalDividers: boolean;
  showVerticalDividers: boolean;
  hoverable: boolean;
  className?: string;
};

export function TableBody<Row>({
  data,
  columns,
  rowKey,
  selectedKeys,
  selectedRowClassName,
  rowClassName,
  rowStyle,
  getCellProps,
  showHorizontalDividers,
  showVerticalDividers,
  hoverable,
  className,
  ...rest
}: TableBodyProps<Row>) {
  return (
    <tbody {...rest} className={buildClassName(className)}>
      {data.map((row, rowIndex) => {
        const currentRowKey = getRowKey(row, rowIndex, rowKey);
        const isSelected = selectedKeys.has(currentRowKey);
        const customClassName =
          typeof rowClassName === "function"
            ? rowClassName(row, rowIndex)
            : rowClassName;

        return (
          <TableRow
            key={currentRowKey}
            row={row}
            rowIndex={rowIndex}
            columns={columns}
            showVerticalDividers={showVerticalDividers}
            getCellProps={getCellProps}
            className={buildClassName(
              isSelected && selectedRowClassName,
              customClassName,
              hoverable && "hover:bg-gray-50",
              showHorizontalDividers &&
                rowIndex < data.length - 1 &&
                "border-b",
            )}
            style={rowStyle?.(row, rowIndex)}
          />
        );
      })}
    </tbody>
  );
}
