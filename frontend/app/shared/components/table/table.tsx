import { Spinner } from "../spinner.js";
import { buildClassName } from "../../utils/build-class-name.js";
import { TableBody } from "./table-body.js";
import { TableFooter } from "./table-footer.js";
import { TableHeader } from "./table-header.js";
import type { EmptyTableBodyProps, TableProps } from "./types.js";

export type {
  TableCellContext,
  TableCellPropsOverride,
  TableColumn,
  TableFooterContext,
  TableHorizontalAlign,
  TableProps,
  TableRowKey,
  TableVerticalAlign,
} from "./types.js";

export function Table<Row>({
  columns,
  data,
  rowKey,
  selectedRowKeys = [],
  selectedRowClassName = "",
  rowClassName,
  rowStyle,
  getCellProps,
  showHeader = true,
  showFooter = true,
  footer,
  showHorizontalDividers = true,
  showVerticalDividers = false,
  hoverable = true,
  loading = false,
  error,
  emptyText = "No hay datos para mostrar.",
  className,
  tableClassName,
  headerClassName,
  bodyClassName,
  footerClassName,
  loadingClassName,
  errorClassName,
  emptyClassName,
  ...tableProps
}: TableProps<Row>) {
  const hasColumnFooter = columns.some(
    (column) => column.footer !== undefined
  );

  const hasData = data.length > 0;

  const hasFooterContent = footer !== undefined || hasColumnFooter;

  const shouldShowFooter = showFooter && hasFooterContent;

  if (loading) {
    return <Spinner label="Cargando" className={loadingClassName} />;
  }

  if (error) {
    return <div className={errorClassName}>{error}</div>;
  }

  return (
    <div className={className}>
      <table
        {...tableProps}
        className={buildClassName("w-full border-collapse", tableClassName)}
      >
        {showHeader && (
          <TableHeader
            columns={columns}
            className={headerClassName}
            showHorizontalDividers={showHorizontalDividers}
            showVerticalDividers={showVerticalDividers}
          />
        )}

        {hasData ? (
          <TableBody
            data={data}
            columns={columns}
            rowKey={rowKey}
            selectedKeys={new Set(selectedRowKeys)}
            selectedRowClassName={selectedRowClassName}
            rowClassName={rowClassName}
            rowStyle={rowStyle}
            getCellProps={getCellProps}
            showHorizontalDividers={showHorizontalDividers}
            showVerticalDividers={showVerticalDividers}
            hoverable={hoverable}
            className={bodyClassName}
          />
        ) : (
          <EmptyTableBody
            colSpan={columns.length}
            emptyText={emptyText}
            className={buildClassName(bodyClassName, emptyClassName)}
          />
        )}

        {shouldShowFooter && (
          <TableFooter
            data={data}
            columns={columns}
            footer={footer}
            showHorizontalDividers={showHorizontalDividers}
            showVerticalDividers={showVerticalDividers}
            className={footerClassName}
          />
        )}
      </table>
    </div>
  );
}

function EmptyTableBody({
  colSpan,
  emptyText,
  className,
}: EmptyTableBodyProps) {
  return (
    <tbody className={className}>
      <tr>
        <td colSpan={colSpan}>{emptyText}</td>
      </tr>
    </tbody>
  );
}
