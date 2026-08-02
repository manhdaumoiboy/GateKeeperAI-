import type { Metadata } from "next";
import { AccessHistory } from "@/components/resident/AccessHistory";

export const metadata: Metadata = {
  title: "Lịch sử ra vào | VKeeper",
  description: "Theo dõi lịch sử ra vào của căn hộ.",
};

export default function AccessHistoryPage() {
  return <AccessHistory />;
}
