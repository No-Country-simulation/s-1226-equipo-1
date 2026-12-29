import type { ComponentProps, ReactNode } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { cellStyles } from "./cell-styles.js";
import type { TableColumn } from "./types.js";
import {
  getCellAlignClassName,
  getCellStyle,
  getColumnClassName,
} from "./utils.js";

type TableFooterProps<Row> = Omit<
  ComponentProps<"tfoot">,
  "className" | "children"
> & {
  data: Row[];
  columns: TableColumn<Row>[];
  footer?: ReactNode;
  showHorizontalDividers: boolean;
  showVerticalDividers: boolean;
  className?: string;
};

function getFooterCellContent<Row>(
  column: TableColumn<Row>,
  rows: Row[]
): ReactNode {
  if (typeof column.footer === "function") {
    return column.footer({ rows, column });
  }

  return column.footer ?? null;
}

export function TableFooter<Row>({
  data,
  columns,
  footer,
  showHorizontalDividers,
  showVerticalDividers,
  className,
  ...rest
}: TableFooterProps<Row>) {
  const hasColumnFooter = columns.some(
    (column) => column.footer !== undefined
  );

  if (!hasColumnFooter && footer === undefined) {
    return null;
  }

  return (
    <tfoot {...rest} className={buildClassName(className)}>
      {hasColumnFooter ? (
        <tr>
          {columns.map((column, columnIndex) => (
            <td
              key={column.key}
              className={buildClassName(
                cellStyles,
                getColumnClassName(
                  column,
                  columnIndex,
                  columns.length,
                  showVerticalDividers
                ),
                getCellAlignClassName(column),
                showHorizontalDividers && "border-t"
              )}
              style={getCellStyle(column)}
            >
              {getFooterCellContent(column, data)}
            </td>
          ))}
        </tr>
      ) : (
        <tr>
          <td
            colSpan={columns.length}
            className={buildClassName(
              showHorizontalDividers && "border-t"
            )}
          >
            {footer}
          </td>
        </tr>
      )}
    </tfoot>
  );
}
