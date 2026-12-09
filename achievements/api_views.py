from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from achievements.models import ClaimedBadge, Goal, Milestone
from achievements.permissions import IsGoalOwner, check_goal_owner
from achievements.serializers import (
    GoalSerializer, MilestoneCardSerializer, ProgressLogSerializer,
)
from achievements.services import build_milestones, can_claim, record_progress


def own_goals(user):
    # Every goal view starts from THIS queryset, so one user can never reach
    # another user's goal. total_done lets Goal.done skip a query per goal.
    return (
        Goal.objects.filter(user=user)
        .select_related("plant")
        .annotate(total_done=Coalesce(Sum("logs__amount"), 0))
        # Explicit: Django ignores Meta.ordering once a query uses GROUP BY (the Sum above)
        .order_by("-created_at", "-id")
    )


@api_view(["GET", "HEAD", "POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsGoalOwner])
def goal_list(request):
    if request.method in ("GET", "HEAD"):
        goals = own_goals(request.user)
        title = request.query_params.get("title", "").strip()
        if title:
            goals = goals.filter(title__icontains=title)
        plant = request.query_params.get("plant", "").strip()
        if plant:
            goals = goals.filter(plant__slug=plant)
        return Response(GoalSerializer(goals, many=True).data)

    serializer = GoalSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "HEAD", "PUT", "PATCH", "DELETE"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsGoalOwner])
def goal_detail(request, goal_id):
    goal = get_object_or_404(own_goals(request.user), pk=goal_id)
    check_goal_owner(request, goal)

    if request.method in ("GET", "HEAD"):
        return Response(GoalSerializer(goal).data)

    if request.method == "DELETE":
        goal.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = GoalSerializer(
        goal, data=request.data, partial=request.method == "PATCH",
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsGoalOwner])
def goal_log(request, goal_id):
    # Plain queryset (no annotation) so goal.done is recalculated after saving the log.
    goal = get_object_or_404(
        Goal.objects.filter(user=request.user).select_related("plant"),
        pk=goal_id,
    )
    check_goal_owner(request, goal)
    if goal.is_complete:
        return Response(
            {"detail": "This goal is already complete."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = ProgressLogSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    log = serializer.save(goal=goal)

    # Same side effects as log_progress_ajax in views.py
    # harvests_logged is derived from ProgressLog rows in services.get_metric().
    # Storing it as well would count every harvest twice.
    if goal.plant.slug == "tomato":
        record_progress(request.user, "tomato_harvests", log.amount)

    return Response(
        {"log": serializer.data, "goal": GoalSerializer(goal).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET", "HEAD"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def milestone_list(request):
    # Visitors can read; they just see 0% everywhere (build_milestones handles anonymous users).
    cards = build_milestones(request.user)
    plant = request.query_params.get("plant", "").strip()
    if plant:
        cards = [
            card for card in cards
            if card["milestone"].plant_id and card["milestone"].plant.slug == plant
        ]
    return Response(MilestoneCardSerializer(cards, many=True).data)


@api_view(["POST"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def milestone_claim(request, slug):
    # Same rules as claim_badge in views.py
    milestone = get_object_or_404(Milestone, slug=slug)
    existing = ClaimedBadge.objects.filter(user=request.user, milestone=milestone).first()

    if existing and existing.status == "PENDING":
        detail, code = f"Your claim for {milestone.title} is waiting for admin approval.", 200
    elif existing and existing.status == "REJECTED":
        return Response(
            {"detail": f"Your claim for {milestone.title} was not approved."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    elif existing:
        detail, code = f"You already have {milestone.title}.", 200
    elif not can_claim(request.user, milestone):
        return Response(
            {"detail": "Not ready yet. Finish the milestone first."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    else:
        # get_or_create: a double click can't crash on the unique (user, milestone) pair
        ClaimedBadge.objects.get_or_create(user=request.user, milestone=milestone)
        detail, code = f"Claim submitted. Waiting for admin approval to unlock {milestone.title}.", 201

    card = next(c for c in build_milestones(request.user) if c["milestone"].id == milestone.id)
    return Response(
        {"detail": detail, "status": card["status"], "milestone": MilestoneCardSerializer(card).data},
        status=code,
    )
