import { ChevronRight } from "lucide-react";
import { buildClassName } from "~/shared/utils/build-class-name";
import {
  noticeDotClassNames,
  noticeToneStyles,
  type NoticeDot,
  type NoticeTone,
} from "~/resident/utils/dashboard-styles";

export type NoticeTrailing =
  | { kind: "badge"; label: string }
  | { kind: "chevron" }
  | { kind: "link"; label: string };

export type Notice = {
  text: string;
  tone: NoticeTone;
  dots: NoticeDot[];
  muted: boolean;
  trailing: NoticeTrailing;
};

export function NoticePill({ text, tone, dots, muted, trailing }: Notice) {
  const toneStyles = noticeToneStyles[tone];

  return (
    <div
      className={buildClassName(
        "flex items-center justify-between px-4 py-2.5 rounded-full bg-card border-2 cursor-pointer",
        toneStyles.className,
      )}
    >
      <div
        className={buildClassName(
          "flex items-center gap-2.5 text-xs sm:text-sm truncate",
          muted ? "text-muted-foreground" : "font-medium text-foreground",
        )}
      >
        {dots.map((dot) => (
          <span
            key={dot}
            className={buildClassName(
              "w-2 h-2 rounded-full shrink-0",
              noticeDotClassNames[dot],
            )}
          />
        ))}
        <span className="truncate">{text}</span>
      </div>
      {trailing.kind === "badge" && (
        <span
          className={buildClassName(
            "px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0",
            toneStyles.badgeClassName,
          )}
        >
          {trailing.label}
        </span>
      )}
      {trailing.kind === "chevron" && (
        <ChevronRight className="w-4 h-4 text-muted-foreground shrink-0" />
      )}
      {trailing.kind === "link" && (
        <button className="text-xs font-semibold text-agua shrink-0 ml-2 cursor-pointer">
          {trailing.label}
        </button>
      )}
    </div>
  );
}
