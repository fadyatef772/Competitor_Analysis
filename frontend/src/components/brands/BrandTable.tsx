import { Link } from "react-router-dom";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { formatNumber, formatPercent } from "@/lib/utils";
import type { Brand } from "@/types/brand";

interface Props {
  brands: Brand[];
}

export function BrandTable({ brands }: Props) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="w-12">#</TableHead>
          <TableHead>Brand</TableHead>
          <TableHead className="text-right">Score</TableHead>
          <TableHead className="text-right">Followers</TableHead>
          <TableHead className="text-right">Eng. rate</TableHead>
          <TableHead className="text-right">Engagement</TableHead>
          <TableHead className="text-right">Egypt</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {brands.map((b, i) => (
          <TableRow key={b.id}>
            <TableCell className="text-muted-foreground">{i + 1}</TableCell>
            <TableCell>
              <Link
                to={`/brands/${b.username}`}
                className="font-medium hover:underline"
              >
                @{b.username}
              </Link>
              {b.full_name && (
                <div className="text-xs text-muted-foreground">{b.full_name}</div>
              )}
            </TableCell>
            <TableCell className="text-right font-mono">
              {b.score.toFixed(1)}
            </TableCell>
            <TableCell className="text-right">{formatNumber(b.followers)}</TableCell>
            <TableCell className="text-right">
              {formatPercent(b.avg_engagement_rate)}
            </TableCell>
            <TableCell className="text-right">
              {formatNumber(b.total_engagement)}
            </TableCell>
            <TableCell className="text-right">
              <Badge variant={b.is_egypt ? "success" : "secondary"}>
                {b.egypt_score.toFixed(2)}
              </Badge>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
