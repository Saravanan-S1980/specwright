import { redirect } from "next/navigation";

export default async function ProjectHome({ params }: PageProps<"/projects/[id]">) {
  const { id } = await params;
  redirect(`/projects/${id}/inputs`);
}
