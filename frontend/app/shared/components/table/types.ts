import type { ComponentProps, CSSProperties, ReactNode } from "react";

export type TableHorizontalAlign = "left" | "center" | "right";

export type TableVerticalAlign = "top" | "middle" | "bottom";

export type TableRowKey = string | number;

export interface TableCellContext<Row> {
  value: unknown;
  row: Row;
  rowIndex: number;
  column: TableColumn<Row>;
  columnIndex: number;
}

export interface TableFooterContext<Row> {
  rows: Row[];
  column: TableColumn<Row>;
}

export interface TableCellPropsOverride {
  className?: string;
  style?: CSSProperties;
  align?: TableHorizontalAlign;
  verticalAlign?: TableVerticalAlign;
}

export interface TableColumn<Row> {
  key: string;
  title: ReactNode;
  accessor?: keyof Row | ((row: Row) => unknown);
  width?: string | number;
  align?: TableHorizontalAlign;
  verticalAlign?: TableVerticalAlign;
  className?: string;
  render?: (context: TableCellContext<Row>) => ReactNode;
  footer?: ReactNode | ((context: TableFooterContext<Row>) => ReactNode);
}

export type TableProps<Row> = Omit<
  ComponentProps<"table">,
  "className" | "children"
> & {
  columns: TableColumn<Row>[];
  data: Row[];

  rowKey?: keyof Row | ((row: Row) => TableRowKey);

  selectedRowKeys?: TableRowKey[];
  selectedRowClassName?: string;

  rowClassName?: string | ((row: Row, rowIndex: number) => string);
  rowStyle?: (row: Row, rowIndex: number) => CSSProperties;

  getCellProps?: (
    context: TableCellContext<Row>
  ) => TableCellPropsOverride;

  showHeader?: boolean;
  showFooter?: boolean;

  footer?: ReactNode;

  showHorizontalDividers?: boolean;
  showVerticalDividers?: boolean;
  hoverable?: boolean;

  loading?: boolean;
  error?: ReactNode;
  emptyText?: ReactNode;

  className?: string;
  tableClassName?: string;
  headerClassName?: string;
  bodyClassName?: string;
  footerClassName?: string;

  loadingClassName?: string;
  errorClassName?: string;
  emptyClassName?: string;
};

export type EmptyTableBodyProps = {
  colSpan: number;
  emptyText: ReactNode;
  className?: string;
};
