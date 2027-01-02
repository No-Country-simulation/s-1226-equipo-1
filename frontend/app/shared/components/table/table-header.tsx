import type { ComponentProps } from "react";

import { buildClassName } from "../../utils/build-class-name.js";
import { headerCellStyles } from "./cell-styles.js";
import type { TableColumn } from "./types.js";
import {
  getCellAlignClassName,
  getCellStyle,
  getColumnClassName,
} from "./utils.js";

type TableHeaderProps<Row> = ComponentProps<"thead"> & {
  columns: TableColumn<Row>[];
  showHorizontalDividers: boolean;
  showVerticalDividers: boolean;
};

export function TableHeader<Row>({
  columns,
  showHorizontalDividers,
  showVerticalDividers,
  className,
  ...rest
}: TableHeaderProps<Row>) {
  return (
    <thead {...rest} className={buildClassName(className)}>
      <tr>
        {columns.map((column, columnIndex) => (
          <th
            key={column.key}
            scope="col"
            className={buildClassName(
              headerCellStyles,
              getColumnClassName(
                column,
                columnIndex,
                columns.length,
                showVerticalDividers,
              ),
              getCellAlignClassName(column),
              showHorizontalDividers && "border-b",
            )}
            style={getCellStyle(column)}
          >
            {column.title}
          </th>
        ))}
      </tr>
    </thead>
  );
}
