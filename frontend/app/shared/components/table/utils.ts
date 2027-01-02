import type { CSSProperties } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import type {
  TableCellPropsOverride,
  TableColumn,
  TableHorizontalAlign,
  TableRowKey,
  TableVerticalAlign,
} from "./types.js";

export function getRowKey<Row>(
  row: Row,
  rowIndex: number,
  rowKey?: keyof Row | ((row: Row) => TableRowKey),
): TableRowKey {
  if (typeof rowKey === "function") {
    return rowKey(row);
  }

  if (rowKey) {
    return row[rowKey] as TableRowKey;
  }

  return rowIndex;
}

export function getCellValue<Row>(
  row: Row,
  accessor?: keyof Row | ((row: Row) => unknown),
): unknown {
  if (!accessor) {
    return undefined;
  }

  if (typeof accessor === "function") {
    return accessor(row);
  }

  return row[accessor];
}

export function getColumnClassName<Row>(
  column: TableColumn<Row>,
  columnIndex: number,
  columnsCount: number,
  showVerticalDividers: boolean,
): string {
  return buildClassName(
    column.className,
    showVerticalDividers && columnIndex < columnsCount - 1 && "border-r",
  );
}

const horizontalAlignClasses: Record<TableHorizontalAlign, string> = {
  left: "text-left",
  center: "text-center",
  right: "text-right",
};

const verticalAlignClasses: Record<TableVerticalAlign, string> = {
  top: "align-top",
  middle: "align-middle",
  bottom: "align-bottom",
};

export function getCellAlignClassName<Row>(
  column: TableColumn<Row>,
  cellProps?: TableCellPropsOverride,
): string {
  const align: TableHorizontalAlign =
    cellProps?.align ?? column.align ?? "left";
  const verticalAlign: TableVerticalAlign | undefined =
    cellProps?.verticalAlign ?? column.verticalAlign;

  return buildClassName(
    horizontalAlignClasses[align],
    verticalAlign && verticalAlignClasses[verticalAlign],
  );
}

export function getCellStyle<Row>(
  column: TableColumn<Row>,
  cellProps?: TableCellPropsOverride,
): CSSProperties {
  return {
    width: column.width,
    ...cellProps?.style,
  };
}
