import asyncio

import pytest

import agentreplay


async def test_cancelled_async_tool_restores_checkpoint_parent():
    started = asyncio.Event()

    @agentreplay.tool(name="child")
    async def child():
        started.set()
        await asyncio.Future()

    @agentreplay.tool(name="parent")
    async def parent():
        try:
            await child()
        finally:
            agentreplay.checkpoint("cleanup")

    agentreplay.init(api_key="key", project_id="proj")
    task = asyncio.create_task(parent())
    await asyncio.wait_for(started.wait(), timeout=5)
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    agentreplay.checkpoint("after cancellation")
    spans = {span.name: span for span in agentreplay.get_recorded_spans()}

    assert spans["after cancellation"].parent_id is None
    assert spans["cleanup"].parent_id == spans["parent"].id
    assert spans["child"].parent_id == spans["parent"].id
    assert spans["child"].error["type"] == "CancelledError"
