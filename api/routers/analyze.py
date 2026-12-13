from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse


from api.api_transform import run_actions
from api.schemas import UserPublic
from api.security import get_current_user
from api.templating import templates
from database.database import get_history

router = APIRouter(prefix="/analyze", tags=["analyze"])

def base_ctx(user: UserPublic, tab:str) -> dict:
    return {
        "name": user.full_name,
        "active_tab": tab,
        "history": get_history(user.username),
    }


@router.get("", response_class=HTMLResponse)
async def analysis(
    request: Request,
    error: str | None = None,
    user: UserPublic = Depends(get_current_user),
):

    ctx = base_ctx(user, "text")
    if error:
        ctx["error"] = {"message": error}

    return templates.TemplateResponse(request, "index.html", ctx)


@router.post("/text", response_class=HTMLResponse)
async def text_result(
    request: Request,
    text: str = Form(...),
    transform: str = Form(""),
    statistic: str = Form(""),
    frequent: int = Form(5, ge=1, le=10),
    user: UserPublic = Depends(get_current_user),
):
    ctx = base_ctx(user, "text")
    if not transform and not statistic:
        ctx["error"] = {"message": "Select at least one action"}
    else:
        ctx.update(run_actions(text, transform, statistic, frequent, user.username))
        ctx["history"] = get_history(user.username)

    return templates.TemplateResponse(request, "index.html", ctx)


@router.post("/file", response_class=HTMLResponse)
async def analyze_file(
    request: Request,
    file: UploadFile = File(...),
    transform: str = Form(""),
    statistic: str = Form(""),
    frequent: int = Form(5, ge=1, le=10),
    user: UserPublic = Depends(get_current_user),
):
    ctx = base_ctx(user, "file")
    ctx["file_name"]= file.filename

    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        ctx["error"] = {"message": str(e)}
        return templates.TemplateResponse(request, "index.html", ctx)

    if not transform and not statistic:
        ctx["error"] = {"message": "Select at least one action"}
    else:
        ctx.update(run_actions(text, transform, statistic, frequent, user.username))
        ctx["history"] = get_history(user.username)

    return templates.TemplateResponse(request, "index.html", ctx)
