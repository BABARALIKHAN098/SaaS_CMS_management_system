import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AttendanceEditor } from "../app/faculty/attendance/roster";
import type { RollCall } from "../lib/api/client";

function sample(): RollCall {
  return {
    meeting: {session_key:"roll",offering_id:"one",class_date:"2026-04-01",code:"FIC101",
      title:"Demo",section:"A",start_time:"09:00",end_time:"10:00",room:null,kind:"regular",
      status:"submitted",can_edit:true,deadline:"2026-04-02T10:00:00Z"},
    version:1,server_time:"2026-04-02T09:59:58Z",remaining_seconds:2,
    students:["001","002"].map(id=>({enrollment_id:id,registration_number:id,
      full_name:"Student "+id,status:null,remark:null})),
  };
}

afterEach(()=>{ cleanup(); vi.useRealTimers(); });

it("requires a complete roster and keeps per-student radio groups independent",()=>{
  render(<AttendanceEditor initial={sample()}/>);
  const save = screen.getByRole("button",{name:"Save attendance"});
  expect(save).toBeDisabled();
  fireEvent.click(screen.getByRole("button",{name:"Mark all present"}));
  expect(save).toBeEnabled();
  const row = within(screen.getByRole("group",{name:"Attendance for 001"}));
  fireEvent.click(row.getByRole("radio",{name:"Leave"}));
  expect(row.getByRole("radio",{name:"Leave"})).toBeChecked();
  expect(screen.getAllByRole("radio",{name:"Present"})[1]).toBeChecked();
  fireEvent.change(screen.getByLabelText("Remark for 001"),{target:{value:"Approved"}});
  expect(screen.getByText("Unsaved changes")).toBeVisible();
});

it("locks corrections at the countdown boundary",()=>{
  vi.useFakeTimers();
  render(<AttendanceEditor initial={sample()}/>);
  expect(screen.getByRole("timer")).toHaveTextContent("2s");
  act(()=>vi.advanceTimersByTime(2000));
  expect(screen.getByText("Locked")).toBeVisible();
  expect(screen.getAllByRole("radio")[0]).toBeDisabled();
  expect(screen.queryByText("Save attendance")).toBeNull();
});

it("shows historical marks without enabling a locked class",()=>{
  const roll=sample();
  roll.meeting.status="locked";
  roll.meeting.can_edit=false;
  roll.students[0].status="late";
  render(<AttendanceEditor initial={roll}/>);
  expect(screen.getAllByRole("radio",{name:"Late"})[0]).toBeChecked();
  expect(screen.getByLabelText("Remark for 001")).toHaveAttribute("readonly");
  expect(screen.queryByText("Mark all present")).toBeNull();
});
