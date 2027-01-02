import type { ComponentProps, ReactNode } from "react";
import { buildClassName } from "../../utils/build-class-name.js";
import { cellStyles } from "./cell-styles.js";
import type {
  TableCellContext,
  TableCellPropsOverride,
  TableColumn,
} from "./types.js";
import {
  getCellAlignClassName,
  getCellStyle,
  getCellValue,
  getColumnClassName,
} from "./utils.js";

type TableCellProps<Row> = Omit<ComponentProps<"td">, "style" | "className"> & {
  row: Row;
  rowIndex: number;
  column: TableColumn<Row>;
  columnIndex: number;
  columnsCount: number;
  showVerticalDividers: boolean;
  getCellProps?: (context: TableCellContext<Row>) => TableCellPropsOverride;
};

export function TableCell<Row>({
  row,
  rowIndex,
  column,
  columnIndex,
  columnsCount,
  showVerticalDividers,
  getCellProps,
  ...rest
}: TableCellProps<Row>) {
  const value = getCellValue(row, column.accessor);

  const context: TableCellContext<Row> = {
    value,
    row,
    rowIndex,
    column,
    columnIndex,
  };

  const cellProps = getCellProps?.(context);

  const content: ReactNode = column.render
    ? column.render(context)
    : (value as ReactNode);

  return (
    <td
      {...rest}
      className={buildClassName(
        cellStyles,
        getColumnClassName(
          column,
          columnIndex,
          columnsCount,
          showVerticalDividers,
        ),
        getCellAlignClassName(column, cellProps),
        cellProps?.className,
      )}
      style={getCellStyle(column, cellProps)}
    >
      {content}
    </td>
  );
}
