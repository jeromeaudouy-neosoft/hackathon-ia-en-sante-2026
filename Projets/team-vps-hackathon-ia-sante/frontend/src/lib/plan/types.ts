// Shared contract between the floor-plan canvas (Track A) and the rest of the interface
// (floor-plan-dashboard proposal, specs/architecture.md, "Canvas contract"). Shared file:
// change it only additively or with every track's agreement (AGENTS.md).

export type RiskLevel = "faible" | "modéré" | "élevé"; // backend risque_chute/encodage.py:niveau
export type MobilityProtocol = "surveillance" | "aide-a-deux" | "autonome"; // D16
export type Side = "top" | "bottom" | "left" | "right";

export type BedSection = { id: string }; // label: bedLabel(room.number, index)

export type Room = {
  id: string;
  number: string; // "201", shown as "ROOM 201"
  x: number; // plan units, multiples of gridSize
  y: number;
  width: number;
  height: number;
  door: Side; // wall drawn with the door arc
  beds: BedSection[]; // ordered, length >= 1
};

export type ZoneKind = "couloir" | "poste-de-soins" | "sanitaires" | "reserve" | "autre";

export type Zone = {
  id: string;
  kind: ZoneKind;
  label: string; // "Poste de soins"
  x: number;
  y: number;
  width: number;
  height: number;
};

export type FloorPlan = {
  width: number; // plan units (1 unit = 1 px at scale 1)
  height: number;
  gridSize: number;
  zones: Zone[];
  rooms: Room[];
};

export type BedOccupant = {
  patientId: string;
  name: string; // full name, shown on the card
  riskLevel: RiskLevel | null; // null: risk not computed
  riskPercent: number | null;
  protocol: MobilityProtocol;
};

export type BedAlert = { alertId: number; code: string; since: string }; // "ALERT-07", ISO time

export type BedView = {
  bedId: string;
  label: string; // "201-A"
  occupant: null | BedOccupant;
  alert: null | BedAlert;
};
