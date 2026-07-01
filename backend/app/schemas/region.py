from datetime import datetime

from pydantic import BaseModel

from app.models import (
    BranchContact,
    BranchLink,
    BranchPerson,
    Competition,
    Document,
    FederationBranch,
    Protocol,
    Region,
)


class RegionMapItem(BaseModel):
    code: str
    slug: str
    name: str
    federal_district: str
    has_data: bool
    data_status: str
    map_path_id: str | None


class ContactOut(BaseModel):
    id: str
    kind: str
    value: str
    label: str | None
    is_primary: bool


class LinkOut(BaseModel):
    id: str
    kind: str
    url: str
    title: str | None
    is_primary: bool
    is_stale: bool


class PersonOut(BaseModel):
    id: str
    full_name: str
    role: str
    email: str | None
    phone: str | None


class BranchOut(BaseModel):
    id: str
    official_name: str
    short_name: str | None
    slug: str
    description: str | None
    status: str
    data_status: str
    last_verified_at: datetime | None
    logo_url: str | None
    logo_thumb_url: str | None
    contacts: list[ContactOut]
    links: list[LinkOut]
    people: list[PersonOut]


class CompetitionOut(BaseModel):
    id: str
    title: str
    discipline: str | None
    level: str | None
    city: str | None
    region_name: str | None
    region_slug: str | None
    starts_on: str
    ends_on: str | None


class ProtocolOut(BaseModel):
    id: str
    title: str
    year: int
    discipline: str | None
    competition_type: str | None
    region_name: str | None
    region_slug: str | None
    file_url: str | None
    external_url: str | None
    created_at: datetime


class DocumentOut(BaseModel):
    id: str
    title: str
    category: str
    description: str | None
    file_url: str | None
    external_url: str | None
    published_on: str | None


class RegionListItem(BaseModel):
    id: str
    code: str
    slug: str
    name: str
    type: str
    federal_district: str
    has_data: bool
    data_status: str
    logo_url: str | None
    branch_name: str | None


class Neighbour(BaseModel):
    slug: str
    name: str


class RegionDetail(BaseModel):
    id: str
    code: str
    slug: str
    name: str
    type: str
    federal_district: str
    has_data: bool
    data_status: str
    updated_at: datetime
    branch: BranchOut | None
    upcoming_competitions: list[CompetitionOut]
    latest_protocols: list[ProtocolOut]
    documents: list[DocumentOut]
    district_neighbours: list[Neighbour]


def contact_to_schema(c: BranchContact) -> ContactOut:
    return ContactOut(
        id=str(c.id), kind=c.kind, value=c.value, label=c.label, is_primary=c.is_primary
    )


def link_to_schema(link: BranchLink) -> LinkOut:
    return LinkOut(
        id=str(link.id),
        kind=link.kind,
        url=link.url,
        title=link.title,
        is_primary=link.is_primary,
        is_stale=link.is_stale,
    )


def person_to_schema(p: BranchPerson) -> PersonOut:
    return PersonOut(id=str(p.id), full_name=p.full_name, role=p.role, email=p.email, phone=p.phone)


def branch_to_schema(branch: FederationBranch) -> BranchOut:
    logo = branch.logo_file
    return BranchOut(
        id=str(branch.id),
        official_name=branch.official_name,
        short_name=branch.short_name,
        slug=branch.slug,
        description=branch.description,
        status=branch.status,
        data_status=branch.data_status,
        last_verified_at=branch.last_verified_at,
        logo_url=logo.public_url if logo else None,
        logo_thumb_url=logo.thumb_public_url if logo else None,
        contacts=[contact_to_schema(c) for c in branch.contacts],
        links=[link_to_schema(li) for li in branch.links],
        people=[person_to_schema(p) for p in branch.people],
    )


def competition_to_schema(c: Competition) -> CompetitionOut:
    return CompetitionOut(
        id=str(c.id),
        title=c.title,
        discipline=c.discipline,
        level=c.level,
        city=c.city,
        region_name=c.region.name if c.region else None,
        region_slug=c.region.slug if c.region else None,
        starts_on=c.starts_on.isoformat(),
        ends_on=c.ends_on.isoformat() if c.ends_on else None,
    )


def protocol_to_schema(p: Protocol) -> ProtocolOut:
    return ProtocolOut(
        id=str(p.id),
        title=p.title,
        year=p.year,
        discipline=p.discipline,
        competition_type=p.competition_type,
        region_name=p.region.name if p.region else None,
        region_slug=p.region.slug if p.region else None,
        file_url=p.file.public_url if p.file else None,
        external_url=p.external_url,
        created_at=p.created_at,
    )


def document_to_schema(d: Document) -> DocumentOut:
    return DocumentOut(
        id=str(d.id),
        title=d.title,
        category=d.category,
        description=d.description,
        file_url=d.file.public_url if d.file else None,
        external_url=d.external_url,
        published_on=d.published_on.isoformat() if d.published_on else None,
    )


def region_to_list_item(region: Region) -> RegionListItem:
    branch = region.branch
    logo = branch.logo_file if branch else None
    return RegionListItem(
        id=str(region.id),
        code=region.code,
        slug=region.slug,
        name=region.name,
        type=region.type,
        federal_district=region.federal_district,
        has_data=region.has_data,
        data_status=region.data_status,
        logo_url=(logo.thumb_public_url or logo.public_url) if logo else None,
        branch_name=branch.official_name if branch else None,
    )
