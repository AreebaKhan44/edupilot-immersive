"""3-D model + simulation API (procedural models, 4D playback) and the student's adaptive Revise page."""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import Lesson, Question
from .roles import is_teacher
from .services import adaptive, procedural, simulation


@login_required
@require_GET
def api_models(request):
    """GET /v1/models  -> list of procedural models (key, title, parts, default simulation)."""
    return JsonResponse({"models": procedural.catalog()})


@login_required
@require_GET
def api_model(request, key):
    """GET /v1/models/<key>  -> geometry (base64 float32 buffers) + part names / info + rig. Generated from parameters, cached."""
    try:
        data = procedural.model_json(key)
    except KeyError:
        raise Http404("Unknown model")
    resp = JsonResponse(data)
    resp["Cache-Control"] = "private, max-age=3600"
    return resp


@login_required
@require_GET
def api_model_glb(request, key):
    """GET /v1/models/<key>.glb -> binary glTF (needs `pip install trimesh`)."""
    try:
        model = procedural.get_model(key)
    except KeyError:
        raise Http404("Unknown model")
    try:
        blob = procedural.export_glb(model)
    except ImportError:
        return HttpResponse("GLB export needs: pip install trimesh", status=501, content_type="text/plain")
    return HttpResponse(blob, content_type="model/gltf-binary")


@login_required
@require_GET
def api_sim(request, name):
    """GET /v1/sim/<name>?duration=8&bpm=72 -> deterministic frames for the model (same input = same output, with a checksum)."""
    if name not in simulation.SIMS:
        raise Http404("Unknown simulation")
    params = {}
    for k, v in request.GET.items():
        if k in ("duration", "bpm", "beat_hz", "step_hz", "angle", "pull", "drag", "restitution"):
            try:
                params[k] = float(v)
            except ValueError:
                pass
        elif k == "engine" and v in ("auto", "builtin"):
            params[k] = v
    if "bpm" in params:
        params["bpm"] = min(180.0, max(40.0, params["bpm"]))
    if "angle" in params:
        params["angle"] = min(1.4, max(0.05, params["angle"]))
    return JsonResponse(simulation.run(name, params))


@login_required
def revise(request):
    """Student: short practice set chosen by the adaptive engine (due questions first, then ones matched to the student's level).
    Answers update mastery / difficulty / schedule. Practice only: it never changes marks."""
    if is_teacher(request.user):
        raise PermissionDenied
    if request.method == "POST":
        results = []
        for q in Question.objects.filter(pk__in=[int(x) for x in request.POST.getlist("qid") if x.isdigit()]).select_related("lesson"):
            try:
                choice = int(request.POST.get(f"q{q.pk}", ""))
            except ValueError:
                continue
            ok = choice == q.answer_index
            adaptive.record_practice(request.user, q, ok)
            results.append({"q": q, "ok": ok, "choice": choice, "answer": q.options[q.answer_index] if q.options else ""})
        return render(request, "immersive/revise.html", {"results": results, "mastery": adaptive.mastery_rows(request.user)})
    lesson_ids = list(Lesson.objects.filter(status=Lesson.PUBLISHED).values_list("pk", flat=True))      # students only practise published lessons
    qs = adaptive.pick_questions(request.user, lesson_ids, 5)
    return render(request, "immersive/revise.html", {"questions": qs, "mastery": adaptive.mastery_rows(request.user)})
