"""
FastAPI 主应用入口 — 纯 REST API
前端由 Vue 3 + Vite 独立提供
"""
import os
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db, get_session, db_session, Resume, JDAnalysis
from backend.docx_parser import parse_docx, auto_match_template
from backend.ai_agent import (
    analyze_jd, generate_greeting,
    generate_interview_questions, generate_interview_report,
)
from backend.config import UPLOAD_DIR

# 初始化应用
app = FastAPI(title="求职喵 API", version="2.0.0")

# CORS — 允许前端开发服务器
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")), name="static")

# 启动时初始化数据库
@app.on_event("startup")
def startup():
    init_db()
    from sqlalchemy import text
    migrations = [
        "ALTER TABLE jd_analyses ADD COLUMN company_name VARCHAR(200) DEFAULT ''",
        "ALTER TABLE jd_analyses ADD COLUMN interview_status VARCHAR(50) DEFAULT ''",
        "ALTER TABLE jd_analyses ADD COLUMN greeting JSON DEFAULT '{}'",
        "ALTER TABLE resumes ADD COLUMN source_filename VARCHAR(200) DEFAULT ''",
        "ALTER TABLE jd_analyses ADD COLUMN interview_score INTEGER DEFAULT 0",
        "ALTER TABLE jd_analyses ADD COLUMN interview_report JSON DEFAULT '{}'",
    ]
    for sql in migrations:
        session = get_session()
        try:
            session.execute(text(sql))
            session.commit()
        except Exception:
            pass
        finally:
            session.close()
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img"), exist_ok=True)


# ==================== API 路由 ====================

@app.post("/api/resume/import")
async def api_import_resume(file: UploadFile = File(...)):
    """上传 DOCX 解析简历"""
    if not file.filename.endswith('.docx'):
        raise HTTPException(status_code=400, detail="请上传 .docx 格式文件")

    # 保存临时文件
    safe_name = os.path.basename(file.filename)
    tmp_path = os.path.join(UPLOAD_DIR, f"tmp_{safe_name}")
    try:
        with open(tmp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 解析 DOCX
        parsed = parse_docx(tmp_path)

        # 自动匹配模板
        template_id = auto_match_template(parsed)

        # 保存到数据库
        session = get_session()
        try:
            resume = Resume(
                name=parsed.get("name", ""),
                source_filename=file.filename or "",
                email=parsed.get("email", ""),
                phone=parsed.get("phone", ""),
                education=parsed.get("education", []),
                experience=parsed.get("experience", []),
                projects=parsed.get("projects", []),
                skills=parsed.get("skills", []),
                self_eval=parsed.get("self_eval", ""),
                template_id=template_id,
                raw_data=parsed,
            )
            session.add(resume)
            session.commit()
            session.refresh(resume)
            result = resume.to_dict()
            result["recommended_template"] = template_id
            return JSONResponse(result)
        finally:
            session.close()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.get("/api/resume/{resume_id}")
async def api_get_resume(resume_id: int):
    """获取简历详情"""
    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")
        return JSONResponse(resume.to_dict())
    finally:
        session.close()


@app.delete("/api/resume/{resume_id}")
async def api_delete_resume(resume_id: int):
    """删除简历"""
    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")
        # 删除关联照片文件
        if resume.photo_path:
            full_path = resume.photo_path.lstrip("/")
            if os.path.exists(full_path):
                try:
                    os.remove(full_path)
                except Exception:
                    pass
        session.delete(resume)
        session.commit()
        return JSONResponse({"success": True})
    finally:
        session.close()


@app.get("/api/resumes")
async def api_list_resumes():
    """获取简历列表"""
    session = get_session()
    try:
        resumes = session.query(Resume).order_by(Resume.updated_at.desc()).all()
        return JSONResponse([r.to_dict() for r in resumes])
    finally:
        session.close()


@app.post("/api/jd/analyze")
async def api_analyze_jd(
    resume_id: int = Form(...),
    jd_content: str = Form(""),
    company_name: str = Form(""),
    jd_title: str = Form(""),
):
    """分析 JD 与简历匹配度"""
    if not jd_content.strip():
        raise HTTPException(status_code=400, detail="请输入JD内容")

    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")

        resume_data = resume.to_dict()

        # 调用 AI 分析
        result = await analyze_jd(jd_content, resume_data)

        # 保存分析结果
        analysis_record = JDAnalysis(
            resume_id=resume_id,
            jd_title=jd_title,
            company_name=company_name or "",
            jd_content=jd_content,
            match_score=result.get("match_score", 0),
            interview_status="pending",
            analysis={
                "score_breakdown": result.get("score_breakdown", {}),
                "strengths": result.get("strengths", []),
                "weaknesses": result.get("weaknesses", []),
                "resume_suggestions": result.get("resume_suggestions", []),
                "skill_gap_analysis": result.get("skill_gap_analysis", {}),
            },
            interview_prep=result.get("interview_prep", {}),
        )
        session.add(analysis_record)
        session.commit()
        session.refresh(analysis_record)

        return JSONResponse(analysis_record.to_dict())
    finally:
        session.close()


@app.get("/api/jd/history/{resume_id}")
async def api_jd_history(resume_id: int):
    """获取某简历的所有 JD 分析历史"""
    session = get_session()
    try:
        analyses = session.query(JDAnalysis).filter(
            JDAnalysis.resume_id == resume_id
        ).order_by(JDAnalysis.created_at.desc()).all()
        return JSONResponse([a.to_dict() for a in analyses])
    finally:
        session.close()


@app.get("/api/jd/analysis/{analysis_id}")
async def api_get_analysis(analysis_id: int):
    """获取单条 JD 分析详情"""
    session = get_session()
    try:
        analysis = session.query(JDAnalysis).filter(JDAnalysis.id == analysis_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="分析记录不存在")
        return JSONResponse(analysis.to_dict())
    finally:
        session.close()



@app.post("/api/jd/greeting")
async def api_generate_greeting(
    resume_id: int = Form(...),
    jd_content: str = Form(""),
    jd_title: str = Form(""),
    company_name: str = Form(""),
):
    """生成打招呼话术"""
    if not jd_content.strip():
        raise HTTPException(status_code=400, detail="请输入JD内容")

    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")

        resume_data = resume.to_dict()
        result = await generate_greeting(jd_content, resume_data, jd_title, company_name)
        # 注入公司名到结果中
        if company_name:
            result["company_name"] = company_name
        return JSONResponse(result)
    finally:
        session.close()


@app.post("/api/jd/analysis/{analysis_id}/save-greeting")
async def api_save_greeting(analysis_id: int, greeting: str = Form("{}")):
    """保存打招呼话术到分析记录"""
    import json
    session = get_session()
    try:
        analysis = session.query(JDAnalysis).filter(JDAnalysis.id == analysis_id).first()
        if not analysis:
            raise HTTPException(status_code=404, detail="分析记录不存在")
        analysis.greeting = json.loads(greeting) if isinstance(greeting, str) else greeting
        session.commit()
        return JSONResponse({"success": True})
    finally:
        session.close()


# ==================== 面试列表 API ====================

@app.get("/api/interviews")
async def api_interview_list():
    """面试列表 — 所有已分析的岗位（待面试 / 已面试）"""
    session = get_session()
    try:
        analyses = session.query(JDAnalysis).filter(
            JDAnalysis.interview_status.in_(["pending", "interviewed"])
        ).order_by(JDAnalysis.created_at.desc()).all()
        return JSONResponse([a.to_dict() for a in analyses])
    finally:
        session.close()


# ==================== 岗位搜索 API ====================



# ==================== 面试列表 API ====================

@app.post("/api/interview/questions")
async def api_interview_questions(
    resume_id: int = Form(...),
    jd_content: str = Form(""),
    round_name: str = Form("hr"),
):
    """生成模拟面试题目"""
    if not jd_content.strip():
        raise HTTPException(status_code=400, detail="请输入JD内容")

    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")

        result = await generate_interview_questions(
            jd_content, resume.to_dict(), round_name
        )
        return JSONResponse(result)
    finally:
        session.close()


@app.post("/api/interview/report")
async def api_interview_report(
    resume_id: int = Form(...),
    interview_log: str = Form(""),
    analysis_id: int = Form(0),
):
    """生成模拟面试评估报告"""
    if not interview_log.strip():
        raise HTTPException(status_code=400, detail="请提供面试记录")

    session = get_session()
    try:
        resume = session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="简历不存在")

        result = await generate_interview_report(resume.to_dict(), interview_log)

        # 将关联分析的 interview_status 更新为已面试，保存面试分数
        if analysis_id:
            analysis = session.query(JDAnalysis).filter(JDAnalysis.id == analysis_id).first()
            if analysis:
                analysis.interview_status = "interviewed"
                analysis.interview_score = result.get("overall_score", 0)
                analysis.interview_report = result
                session.commit()

        return JSONResponse(result)
    finally:
        session.close()


# ==================== 前端服务（生产模式） ====================

FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/favicon.ico")
    async def favicon():
        for ext in ["png", "svg", "ico"]:
            p = FRONTEND_DIST / f"favicon.{ext}"
            if p.exists():
                return FileResponse(p)
        raise HTTPException(status_code=404)

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        """SPA fallback — 所有非 API 路由返回 index.html"""
        if full_path.startswith("api/") or full_path.startswith("static/"):
            raise HTTPException(status_code=404)
        index_path = FRONTEND_DIST / "index.html"
        if index_path.exists():
            return HTMLResponse(index_path.read_text(encoding="utf-8"))
        return JSONResponse({"message": "Frontend not built. Run: cd frontend && npm run build"}, status_code=404)


# ==================== 启动入口 ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8000, reload=True)
