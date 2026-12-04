import { bedRects, ROOM_HEADER_HEIGHT } from "@/lib/plan/geometry";
import type { BedView, Room } from "@/lib/plan/types";

import { BedCard } from "./BedCard";

export type RoomBoxProps = {
  room: Room;
  beds: Record<string, BedView>;
  selectedBedId: string | null;
  onBedClick?: (bedId: string) => void;
};

/** A room: header with its number, then one equal full-height section per bed. */
export function RoomBox({ room, beds, selectedBedId, onBedClick }: RoomBoxProps) {
  const rects = bedRects(room);
  return (
    <section
      aria-label={`Chambre ${room.number}`}
      className="absolute flex flex-col overflow-hidden rounded-md border-2 border-outline bg-surface-container-lowest"
      style={{ left: room.x, top: room.y, width: room.width, height: room.height }}
    >
      <header
        className="flex shrink-0 items-center px-gutter-md font-headline text-headline-md font-bold text-on-surface uppercase"
        style={{ height: ROOM_HEADER_HEIGHT }}
      >
        Chambre {room.number}
      </header>
      <div className="flex min-h-0 flex-1">
        {rects.map((rect, index) => (
          <div
            key={rect.id}
            className={`min-w-0 flex-1 ${index > 0 ? "border-l-2 border-dashed border-outline-variant" : ""}`}
          >
            <BedCard
              label={rect.label}
              view={beds[rect.id]}
              selected={selectedBedId === rect.id}
              onClick={onBedClick ? () => onBedClick(rect.id) : undefined}
            />
          </div>
        ))}
      </div>
    </section>
  );
}
