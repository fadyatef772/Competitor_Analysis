import { useState } from "react";
import { BookMarked, Folder, Plus, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useCollections, useCreateCollection, useDeleteCollection } from "@/hooks/useIntelligence";

const COLLECTION_COLORS = [
  "#6366f1", "#8b5cf6", "#ec4899", "#f59e0b", "#10b981", "#3b82f6",
];

type Collection = {
  id: string;
  name: string;
  description: string;
  color: string;
  item_count: number;
  created_at: string;
};

export function CollectionsPage() {
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [color, setColor] = useState(COLLECTION_COLORS[0]);

  const { data, isLoading } = useCollections();
  const createCollection = useCreateCollection();
  const deleteCollection = useDeleteCollection();

  const collections: Collection[] = data?.collections ?? [];

  const handleCreate = async () => {
    if (!name.trim()) return;
    await createCollection.mutateAsync({ name, description, color });
    setName("");
    setDescription("");
    setColor(COLLECTION_COLORS[0]);
    setShowCreate(false);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Saved Collections"
        description="Your reusable marketing intelligence library — save hooks, posts, and frameworks"
        actions={
          <Button onClick={() => setShowCreate(!showCreate)} className="gap-1.5">
            <Plus className="h-4 w-4" />
            New Collection
          </Button>
        }
      />

      {/* Create form */}
      {showCreate && (
        <Card>
          <CardContent className="p-4 space-y-3">
            <h3 className="text-sm font-semibold">New Collection</h3>
            <Input
              placeholder="Collection name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <Input
              placeholder="Description (optional)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
            {/* Color picker */}
            <div>
              <p className="mb-2 text-xs text-muted-foreground">Color</p>
              <div className="flex gap-2">
                {COLLECTION_COLORS.map((c) => (
                  <button
                    key={c}
                    onClick={() => setColor(c)}
                    className="h-6 w-6 rounded-full transition-transform hover:scale-110"
                    style={{
                      background: c,
                      boxShadow: color === c ? `0 0 0 2px white, 0 0 0 3px ${c}` : undefined,
                    }}
                  />
                ))}
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                onClick={handleCreate}
                disabled={!name.trim() || createCollection.isPending}
              >
                {createCollection.isPending ? "Creating…" : "Create"}
              </Button>
              <Button variant="ghost" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Collections grid */}
      {isLoading ? (
        <LoadingSpinner label="Loading collections…" />
      ) : collections.length === 0 ? (
        <EmptyState
          title="No collections yet"
          description="Create a collection to start saving viral hooks, posts, and frameworks."
          icon={<BookMarked className="h-10 w-10 text-muted-foreground/30" />}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {collections.map((c) => (
            <CollectionCard
              key={c.id}
              collection={c}
              onDelete={() => {
                if (confirm(`Delete "${c.name}"?`)) {
                  deleteCollection.mutate(c.id);
                }
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function CollectionCard({
  collection,
  onDelete,
}: {
  collection: Collection;
  onDelete: () => void;
}) {
  return (
    <Card className="group transition-all hover:border-primary/30">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2.5">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-lg"
              style={{ background: collection.color + "20", border: `1px solid ${collection.color}40` }}
            >
              <Folder className="h-4 w-4" style={{ color: collection.color }} />
            </div>
            <div>
              <CardTitle className="text-sm font-semibold leading-tight">
                {collection.name}
              </CardTitle>
              {collection.description && (
                <p className="text-[11px] text-muted-foreground">{collection.description}</p>
              )}
            </div>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7 opacity-0 group-hover:opacity-100"
            onClick={onDelete}
          >
            <Trash2 className="h-3.5 w-3.5 text-muted-foreground" />
          </Button>
        </div>
      </CardHeader>
      <CardContent className="pb-3">
        <div className="flex items-center justify-between">
          <span className="text-[11px] text-muted-foreground">
            {collection.item_count} item{collection.item_count !== 1 ? "s" : ""}
          </span>
          <Link
            to={`/collections/${collection.id}`}
            className="text-[11px] text-primary hover:underline"
          >
            View →
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
